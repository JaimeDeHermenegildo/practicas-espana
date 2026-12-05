"""Punto de entrada: revisa todas las empresas, actualiza docs/data.json y docs/index.html.

Uso:  python -m scraper.main
"""
import json
import logging
import sys
import zlib
from datetime import date, datetime, timezone
from pathlib import Path

from . import classify
from .config import COMPANIES, DEADLINE_NOTES, MAX_DETAIL_FETCHES, PROCESS
from .sources import SOURCES

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "docs" / "data.json"
HTML_FILE = ROOT / "docs" / "index.html"
TEMPLATE = ROOT / "site" / "template.html"

log = logging.getLogger("practicas")

# Campos que se conservan de una ejecución a otra (lo que costó leer en la página de detalle)
KEEP = ["pay", "payText", "deadline", "start", "first_seen", "detailed", "updated", "posted", "city"]


def load_previous():
    if not DATA_FILE.exists():
        return {}
    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {i["uid"]: i for i in data.get("items", []) if "uid" in i}


def stable_id(uid):
    return zlib.crc32(uid.encode()) % 10_000_000


def build(today=None, fetchers=None):
    """fetchers permite sustituir las fuentes en las pruebas sin internet."""
    today = today or date.today()
    fetchers = fetchers or SOURCES
    prev = load_previous()
    items, report, details_left = [], {}, MAX_DETAIL_FETCHES

    for cfg in COMPANIES:
        name, kind = cfg["name"], cfg["source"]
        if kind not in fetchers:
            report[name] = "sin recolector (fase 2)"
            continue
        src = fetchers[kind]
        try:
            raw = src.fetch_list(cfg)
        except Exception as e:  # si una web falla, se mantienen sus ofertas anteriores
            log.warning("%s: error al leer el listado (%s). Se conservan las ofertas anteriores.", name, e)
            kept = [i for i in prev.values() if i["company"] == name]
            items.extend(kept)
            report[name] = f"ERROR ({type(e).__name__}); conservadas {len(kept)}"
            continue

        found = 0
        for r in raw:
            if not classify.is_internship(r["title"]):
                continue
            old = prev.get(r["uid"], {})
            it = {k: old[k] for k in KEEP if k in old}
            it.update({k: v for k, v in r.items() if not k.startswith("_") and v is not None})
            it.setdefault("first_seen", today.isoformat())

            # Página de detalle solo para ofertas nuevas (o sin leer todavía)
            if not it.get("detailed") and r.get("_detail") and details_left > 0:
                details_left -= 1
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
                    log.info("%s: no se pudo leer el detalle de %s (%s)", name, r["url"], e)

            city = classify.city_of(it["title"], it.get("location", ""))
            if city is None and r.get("_spain_facet"):
                city = "España"
            if city is None:
                continue  # no es en España
            it["city"] = city
            classify.category_fields(it)
            it.setdefault("pay", "No publicada")
            if it.get("deadline") and it["deadline"] < today.isoformat():
                continue  # ya ha cerrado
            if not it.get("deadline"):
                it["deadlineNote"] = DEADLINE_NOTES.get(name, "Sin fecha publicada")
            it["check"] = "portal"
            it["id"] = stable_id(it["uid"])
            it.pop("location", None)
            items.append(it)
            found += 1
        report[name] = f"{found} prácticas"

    # Quitar duplicados por uid
    uniq = {}
    for it in items:
        uniq[it["uid"]] = it
    items = sorted(uniq.values(), key=lambda i: (i.get("posted") or "", i["company"]), reverse=True)

    with_offers = {i["company"] for i in items}
    status = {}
    for cfg in COMPANIES:
        n = cfg["name"]
        if n in with_offers:
            continue
        status[n] = ("Todavía no se revisa automáticamente (próxima fase). Consulta su web de empleo."
                     if cfg["source"] not in fetchers else
                     "Ninguna práctica abierta en España en la última revisión.")

    data = {
        "updated": today.isoformat(),
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "items": items, "status": status, "process": PROCESS, "report": report,
    }
    return data


def write(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    page = TEMPLATE.read_text(encoding="utf-8")
    embedded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    HTML_FILE.write_text(page.replace("/*DATA*/null", embedded), encoding="utf-8")


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    data = build()
    if not data["items"]:
        log.error("No se ha encontrado ninguna oferta: no se sobrescribe la web por seguridad.")
        sys.exit(1)
    write(data)
    for k, v in data["report"].items():
        log.info("%-18s %s", k, v)
    log.info("Total: %d ofertas", len(data["items"]))


if __name__ == "__main__":
    main()
