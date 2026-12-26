"""Plataformas de empleo con API pública y abierta (las usan muchas startups y firmas medianas).

  greenhouse       boards-api.greenhouse.io/v1/boards/<slug>/jobs
  lever            api.lever.co/v0/postings/<slug>
  smartrecruiters  api.smartrecruiters.com/v1/companies/<slug>/postings
  workable         apply.workable.com/api/v1/widget/accounts/<slug>
  ashby            api.ashbyhq.com/posting-api/job-board/<slug>
  recruitee        <slug>.recruitee.com/api/offers/

Además, discover() prueba, para cada empresa del Excel, si tiene portal en alguna
de ellas (p. ej. "glovo" en Greenhouse). Solo se acepta cuando el nombre de la empresa
que devuelve la plataforma coincide con el del Excel, para no mezclar empresas.
"""
from datetime import datetime, timezone

from .. import http
from ..companies import GENERIC, key

KINDS = ["greenhouse", "smartrecruiters", "workable", "recruitee", "lever", "ashby"]
# Plataformas que no devuelven el nombre de la empresa: solo se aceptan con un nombre muy específico
STRICT = {"lever", "ashby"}


def _iso(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):  # milisegundos (Lever)
        return datetime.fromtimestamp(v / 1000, tz=timezone.utc).date().isoformat()
    return str(v)[:10]


def _row(cfg, rid, title, url, location, posted, spain=False):
    return {"uid": f"{cfg['name']}|{cfg['source']}|{rid}", "company": cfg["name"], "title": (title or "").strip(),
            "location": location or "", "url": url, "posted": _iso(posted), "postedText": None,
            "_detail": None, "_spain_facet": spain}


# ---------- Lectura de un portal ya conocido ----------
def fetch_list(cfg):
    kind, slug = cfg["source"], cfg["slug"]
    if kind == "greenhouse":
        data = http.get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
        return [_row(cfg, j["id"], j.get("title"), j.get("absolute_url"), (j.get("location") or {}).get("name"),
                     j.get("first_published") or j.get("updated_at")) for j in data.get("jobs", [])]
    if kind == "lever":
        data = http.get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        return [_row(cfg, j["id"], j.get("text"), j.get("hostedUrl"),
                     " ".join(filter(None, [(j.get("categories") or {}).get("location"), j.get("country")])),
                     j.get("createdAt")) for j in data]
    if kind == "smartrecruiters":
        out, offset = [], 0
        while offset < 500:
            data = http.get_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?country=es&limit=100&offset={offset}")
            rows = data.get("content") or []
            for j in rows:
                loc = j.get("location") or {}
                if cfg.get("title_filter") and cfg["title_filter"].lower() not in (j.get("name") or "").lower():
                    continue
                out.append(_row(cfg, j["id"], j.get("name"), f"https://jobs.smartrecruiters.com/{slug}/{j['id']}",
                                " ".join(filter(None, [loc.get("city"), loc.get("region"), "Spain"])), j.get("releasedDate"), True))
            if len(rows) < 100:
                break
            offset += 100
        return out
    if kind == "workable":
        data = http.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
        return [_row(cfg, j.get("shortcode"), j.get("title"), j.get("url") or j.get("shortlink"),
                     " ".join(filter(None, [j.get("city"), j.get("state"), j.get("country")])), j.get("published_on"))
                for j in data.get("jobs", [])]
    if kind == "ashby":
        data = http.get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        out = []
        for j in data.get("jobs", []):
            addr = ((j.get("address") or {}).get("postalAddress") or {})
            out.append(_row(cfg, j.get("id"), j.get("title"), j.get("jobUrl"),
                            " ".join(filter(None, [j.get("location"), addr.get("addressLocality"), addr.get("addressCountry")])),
                            j.get("publishedAt")))
        return out
    if kind == "recruitee":
        data = http.get_json(f"https://{slug}.recruitee.com/api/offers/")
        return [_row(cfg, j.get("id"), j.get("title"), j.get("careers_url"),
                     " ".join(filter(None, [j.get("city"), j.get("country")])), j.get("published_at"))
                for j in data.get("offers", [])]
    raise ValueError(f"plataforma desconocida: {kind}")


def fetch_detail(cfg, item):
    return {}


# ---------- Descubrimiento: ¿tiene esta empresa portal en alguna plataforma? ----------
def slugs_for(company):
    """Posibles identificadores de la empresa en las plataformas: 'glovo', 'clarity-ai', 'clarityai'…"""
    out = []
    for a in sorted(company["aliases"], key=len, reverse=True):
        words = a.split()
        for s in ("".join(words), "-".join(words)):
            if len(s) >= 3 and s not in out:
                out.append(s)
    return out[:2]


def _name_ok(found_name, company):
    return bool(found_name) and key(found_name) in company["aliases"] | {key(company["name"])}


def probe(kind, slug, company):
    """Devuelve True si <slug> en <kind> es claramente esta empresa."""
    if kind == "greenhouse":
        d = http.probe_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}")
        return bool(d) and _name_ok(d.get("name"), company)
    if kind == "workable":
        d = http.probe_json(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
        return bool(d) and _name_ok(d.get("name"), company)
    if kind == "smartrecruiters":
        d = http.probe_json(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=5")
        rows = (d or {}).get("content") or []
        return any(_name_ok((r.get("company") or {}).get("name"), company) for r in rows)
    if kind == "recruitee":
        d = http.probe_json(f"https://{slug}.recruitee.com/api/offers/")
        rows = (d or {}).get("offers") or []
        return any(_name_ok(r.get("company_name"), company) for r in rows)
    # Lever y Ashby no dicen el nombre de la empresa: solo con un identificador largo y no genérico
    main = key(company["name"]).replace(" ", "")
    if slug.replace("-", "") != main or len(main) < 6 or set(key(company["name"]).split()) <= GENERIC:
        return False
    if kind == "lever":
        d = http.probe_json(f"https://api.lever.co/v0/postings/{slug}?mode=json&limit=1")
        return isinstance(d, list) and len(d) > 0
    if kind == "ashby":
        d = http.probe_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        return bool(d) and len(d.get("jobs") or []) > 0
    return False


def discover(company, budget):
    """Prueba las plataformas para una empresa. Devuelve ({kind, slug} o None, peticiones usadas)."""
    used = 0
    for slug in slugs_for(company):
        for kind in KINDS:
            if used >= budget:
                return None, used
            used += 1
            try:
                if probe(kind, slug, company):
                    return {"kind": kind, "slug": slug}, used
            except Exception:
                pass
    return None, used

