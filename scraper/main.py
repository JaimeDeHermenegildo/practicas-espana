"""Punto de entrada: revisa todas las empresas, actualiza docs/data.json y docs/index.html.

Uso:  python -m scraper.main

Fuentes, por orden de preferencia (si una oferta sale en varias, gana la primera):
  1. Portales configurados en config.py (Workday, Oracle, SuccessFactors, BNP, SmartRecruiters…)
  2. Portales descubiertos solos (Greenhouse, Lever, SmartRecruiters, Workable, Ashby, Recruitee)
  3. Ofertas añadidas a mano en data/manual.json
  4. Adzuna, para el resto de empresas del Excel (si hay claves)
"""
import json
import logging
import sys
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import classify, companies as comp
from .config import (COMPANIES, DEADLINE_NOTES, DISCOVERY_BUDGET, DISCOVERY_RETRY_DAYS,
                     MAX_DETAIL_FETCHES, PROCESS)
from .sources import SOURCES, adzuna, publicos

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "docs" / "data.json"
HTML_FILE = ROOT / "docs" / "index.html"
ATS_FILE = ROOT / "docs" / "portales.json"
MANUAL_FILE = ROOT / "data" / "manual.json"
TEMPLATE = ROOT / "site" / "template.html"

log = logging.getLogger("practicas")

# Campos que se conservan de una ejecución a otra (lo que costó leer en la página de detalle)
KEEP = ["pay", "payText", "deadline", "start", "first_seen", "detailed", "updated", "posted", "city"]
RANK = {"portal": 0, "index": 1, "adzuna": 2}
# Si el título no dice el área, se usa la hoja del Excel de la empresa
SECTOR_AREA = {"Finanzas": "Finanzas (general)", "Consultoría": "Consultoría", "Auditoría": "Auditoría",
               "Tecnología": "Tecnología y datos", "Contabilidad y fiscal": "Fiscal"}


def _read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def load_previous():
    return {i["uid"]: i for i in _read(DATA_FILE, {}).get("items", []) if "uid" in i}


def stable_id(uid):
    return zlib.crc32(uid.encode()) % 10_000_000


class Run:
    def __init__(self, today, prev, matcher):
        self.today, self.prev, self.matcher = today, prev, matcher
        self.items, self.report, self.details_left = [], {}, MAX_DETAIL_FETCHES

    def keep_previous(self, prefix, label, err):
        kept = [i for i in self.prev.values() if i["uid"].startswith(prefix)
                and not (i.get("deadline") and i["deadline"] < self.today.isoformat())]
        self.items.extend(kept)
        self.report[label] = f"ERROR ({err}); conservadas {len(kept)}"

    def add(self, raw, src=None, cfg=None, check="portal"):
        """Filtra (¿práctica? ¿en España? ¿abierta?) y completa una lista de ofertas. Devuelve cuántas entran."""
        found = 0
        for r in raw:
            if not r.get("title") or not r.get("url") or not classify.is_internship(r["title"]):
                continue
            old = self.prev.get(r["uid"], {})
            it = {k: old[k] for k in KEEP if k in old}
            it.update({k: v for k, v in r.items() if not k.startswith("_") and v is not None})
            it.setdefault("first_seen", self.today.isoformat())
            if r.get("_text") is not None and not it.get("detailed"):
                pay, pay_text = classify.pay_from_text(r["_text"])
                it["pay"], it["payText"] = pay, r.get("_pay_text") or pay_text
                if r.get("_pay_text"):
                    it["pay"] = "Salario publicado"
                it["detailed"] = True

            if src and not it.get("detailed") and r.get("_detail") and self.details_left > 0:
                self.details_left -= 1
                try:
                    d = src.fetch_detail(cfg, r)
                    if d.get("filled"):
                        continue  # BNP marca las ya cubiertas
                    pay, pay_text = classify.pay_from_text(d.get("text", ""))
                    it["pay"], it["payText"] = pay, pay_text
                    for k in ("deadline", "start", "posted"):
                        if d.get(k) and not it.get(k):
                            it[k] = d[k]
                    if d.get("location"):
                        it["location"] = (it.get("location", "") + " " + d["location"]).strip()
                    if d.get("updated"):
                        it["updated"] = True
                    it["detailed"] = True
                except Exception as e:
                    log.info("%s: no se pudo leer el detalle de %s (%s)", it["company"], r["url"], e)

            city = classify.city_of(it["title"], it.get("location", ""))
            if city is None and r.get("_spain_facet"):
                city = "España"
            if city is None:
                continue  # no es en España
            it["city"] = city
            classify.category_fields(it)
            it.setdefault("pay", "No publicada")
            if it.get("deadline") and it["deadline"] < self.today.isoformat():
                continue  # ya ha cerrado
            if not it.get("deadline"):
                it["deadlineNote"] = DEADLINE_NOTES.get(it["company"], "Sin fecha publicada")
            it["check"] = check
            it["id"] = stable_id(it["uid"])
            it.pop("location", None)
            self.items.append(it)
            found += 1
        return found

    def source(self, cfg, src, label=None):
        label = label or cfg["name"]
        try:
            raw = src.fetch_list(cfg)
        except Exception as e:  # si una web falla, se mantienen sus ofertas anteriores
            log.warning("%s: error al leer el listado (%s). Se conservan las ofertas anteriores.", label, e)
            self.keep_previous(cfg["name"] + "|", label, str(e)[:80] or type(e).__name__)
            return
        n = self.add(raw, src, cfg)
        tag = "" if cfg.get("verificado", True) else " (portal sin verificar: funciona)"
        self.report[label] = f"{n} prácticas{tag}"


def discovery(run, companies, configured, cache, today, fetchers):
    """Lee los portales ya descubiertos y prueba unas cuantas empresas nuevas en cada ejecución."""
    src = fetchers.get("publicos", publicos)
    budget = DISCOVERY_BUDGET
    retry_before = (today - timedelta(days=DISCOVERY_RETRY_DAYS)).isoformat()
    order = sorted(companies.items(), key=lambda kv: comp.TIERS.index(kv[1]["tier"]))  # primero las más grandes
    for name, c in order:
        if name in configured or budget <= 0:
            continue
        info = cache.get(name)
        if info and (info.get("kind") or info.get("checked", "") > retry_before):
            continue
        found, used = src.discover(c, budget)
        budget -= used
        if found:
            cache[name] = {**found, "checked": today.isoformat()}
            log.info("Portal descubierto: %s -> %s/%s", name, found["kind"], found["slug"])
        elif budget > 0:
            cache[name] = {"checked": today.isoformat()}
    n_found = 0
    for name, info in cache.items():
        if not info.get("kind") or name in configured or name not in companies:
            continue
        cfg = {"name": name, "source": info["kind"], "slug": info["slug"]}
        run.source(cfg, src, f"{name} ({info['kind']})")
        n_found += 1
    return n_found


def manual_items(run, today):
    """Ofertas añadidas a mano (data/manual.json). Cada una se muestra hasta su fecha «hasta» o su cierre."""
    rows = []
    for m in _read(MANUAL_FILE, []):
        if m.get("hasta", "9999") < today.isoformat():
            continue
        r = {k: v for k, v in m.items() if k not in ("hasta", "nota")}
        r["uid"] = f"{m['company']}|manual|{m['url']}|{m['title']}"
        r["location"] = m.get("city", "") + " Spain"
        r["_spain_facet"] = True
        rows.append(r)
    n = run.add(rows, check="index")
    run.report["Añadidas a mano"] = f"{n} prácticas"


def keep_adzuna(prev, today):
    return [i for i in prev.values() if i.get("check") == "adzuna"
            and not (i.get("deadline") and i["deadline"] < today.isoformat())]


def dedupe(items):
    """Quita repetidas: misma uid, o misma empresa + título + ciudad (gana la fuente más fiable)."""
    by_uid = {}
    for it in items:
        by_uid[it["uid"]] = it
    best = {}
    for it in by_uid.values():
        k = (it["company"], comp.key(it["title"]), it["city"])
        if k not in best or RANK.get(it["check"], 9) < RANK.get(best[k]["check"], 9):
            best[k] = it
    return list(best.values())


def build(today=None, fetchers=None, companies=None, now=None):
    """fetchers/companies permiten sustituir las fuentes y el Excel en las pruebas sin internet."""
    today = today or date.today()
    now = now or datetime.now(timezone.utc)
    fetchers = fetchers or SOURCES
    companies = companies if companies is not None else comp.load()
    matcher = comp.Matcher(companies)
    prev = load_previous()
    cache = _read(ATS_FILE, {})
    run = Run(today, prev, matcher)

    # 1. Portales configurados
    configured = set()
    for cfg in COMPANIES:
        configured.add(cfg["name"])
        configured.update((cfg.get("brands") or {}).values())
        if cfg["source"] not in fetchers:
            run.report[cfg["name"]] = "sin recolector"
            continue
        run.source(cfg, fetchers[cfg["source"]])

    # 2. Portales descubiertos
    n_disc = discovery(run, companies, configured, cache, today, fetchers)
    run.report["Portales descubiertos"] = f"{n_disc} empresas con portal propio detectado"

    # 3. A mano
    manual_items(run, today)

    # 4. Adzuna
    az = fetchers.get("adzuna", adzuna)
    had_prev = any(i.get("check") == "adzuna" for i in prev.values())
    if not all(az.keys()):
        run.report["Adzuna"] = "sin claves (añade ADZUNA_APP_ID y ADZUNA_APP_KEY en GitHub para cubrir más empresas)"
    elif az.due(now, had_prev):
        try:
            ads = az.fetch_ads()
            n = run.add(az.to_items(ads, matcher), check="adzuna")
            run.report["Adzuna"] = f"{n} prácticas de empresas del Excel (de {len(ads)} anuncios revisados)"
        except Exception as e:
            kept = keep_adzuna(prev, today)
            run.items.extend(kept)
            run.report["Adzuna"] = f"ERROR ({str(e)[:80]}); conservadas {len(kept)}"
    else:
        kept = keep_adzuna(prev, today)
        run.items.extend(kept)
        run.report["Adzuna"] = f"no tocaba en esta hora; conservadas {len(kept)}"

    # Clasificación de la empresa (Excel) y área por defecto
    items = dedupe(run.items)
    for it in items:
        c = companies.get(it["company"]) or companies.get(matcher.find(it["company"]) or "")
        it["tier"] = c["tier"] if c else "SME"
        it["sector"] = c["sectors"][0] if c else ""
        if it.get("area") == "Varias áreas" and it["sector"] in SECTOR_AREA:
            it["area"] = SECTOR_AREA[it["sector"]]
    items.sort(key=lambda i: (i.get("posted") or "", i["company"]), reverse=True)

    with_offers = {i["company"] for i in items}
    no_offers = {t: [] for t in comp.TIERS}
    for name, c in companies.items():
        if name not in with_offers:
            no_offers[c["tier"]].append(name)
    tiers = {t: sum(1 for c in companies.values() if c["tier"] == t) for t in comp.TIERS}

    data = {
        "updated": today.isoformat(),
        "updatedAt": now.isoformat(timespec="minutes"),
        "items": items, "noOffers": no_offers, "tiers": tiers, "companies": len(companies),
        "process": PROCESS, "report": run.report,
        "_portales": cache,
    }
    return data


def write(data):
    data = dict(data)
    cache = data.pop("_portales", None)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if cache is not None:
        ATS_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    page = TEMPLATE.read_text(encoding="utf-8")
    slim = {k: v for k, v in data.items() if k != "report"}
    slim["items"] = [{k: v for k, v in i.items() if k not in ("uid", "first_seen", "detailed")} for i in data["items"]]
    embedded = json.dumps(slim, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    HTML_FILE.write_text(page.replace("/*DATA*/null", embedded), encoding="utf-8")


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    data = build()
    if not data["items"]:
        log.error("No se ha encontrado ninguna oferta: no se sobrescribe la web por seguridad.")
        sys.exit(1)
    write(data)
    for k, v in data["report"].items():
        log.info("%-32s %s", k, v)
    log.info("Total: %d ofertas de %d empresas", len(data["items"]), len({i["company"] for i in data["items"]}))


if __name__ == "__main__":
    main()
