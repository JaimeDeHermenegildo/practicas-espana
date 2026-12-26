"""Portales Workday (*.myworkdayjobs.com): Santander, BBVA, Deutsche Bank, Citi, Marsh McLennan…

Workday tiene detrás de cada portal una API JSON pública (la misma que usa
la propia página): POST /wday/cxs/<tenant>/<site>/jobs

- El filtro "España" se descubre solo: se pide la lista sin filtros y se busca,
  entre los filtros que ofrece el portal, el valor "Spain"/"España".
- Con filtro de España se leen todas las ofertas de España (sin palabras clave).
  Sin él, se buscan unas pocas palabras clave, para no hacer cientos de peticiones.
"""
import re
from datetime import date, timedelta

from .. import http
from ..classify import norm

TERMS_NO_FACET = ["intern", "internship", "practicas", "becas", "graduate", "trainee", "off-cycle", "summer"]
SPAIN_NAMES = {"spain", "espana", "es"}


def _api(cfg):
    return f"https://{cfg['host']}/wday/cxs/{cfg['tenant']}/{cfg['site']}"


def parse_posted(text, today=None):
    """'Posted Today' / 'Posted Yesterday' / 'Posted 3 Days Ago' / 'Posted 30+ Days Ago'."""
    today = today or date.today()
    t = (text or "").lower()
    if "today" in t or "hoy" in t:
        return today.isoformat(), None
    if "yesterday" in t or "ayer" in t:
        return (today - timedelta(days=1)).isoformat(), None
    m = re.search(r"(\d+)\+", t)
    if m:
        return None, f"Hace más de {m.group(1)} días"
    m = re.search(r"(\d+)", t)
    if m:
        return (today - timedelta(days=int(m.group(1)))).isoformat(), None
    return None, None


def find_spain_facet(facets):
    """Busca en la lista de filtros de Workday el valor de España. Devuelve {parametro: [id]} o None."""
    def walk(nodes, param=None):
        for f in nodes or []:
            p = f.get("facetParameter") or param
            for v in f.get("values") or []:
                if v.get("values"):  # grupo anidado (p. ej. locationMainGroup -> locationCountry)
                    r = walk([v], p)
                    if r:
                        return r
                    continue
                if norm(v.get("descriptor", "")) in SPAIN_NAMES and v.get("id"):
                    return {v.get("facetParameter") or p: [v["id"]]}
        return None
    return walk(facets)


def brand_of(cfg, title):
    """Portales compartidos por varias marcas (p. ej. Marsh McLennan): la marca va en el título."""
    brands = cfg.get("brands")
    if not brands:
        return cfg["name"]
    t = norm(title)
    for word, name in brands.items():
        if word in t:
            return name
    return cfg.get("default_brand", cfg["name"])


def _page(cfg, facets, term, offset):
    body = {"appliedFacets": facets or {}, "limit": 20, "offset": offset, "searchText": term}
    return http.post_json(_api(cfg) + "/jobs", body)


def fetch_list(cfg):
    facets = cfg.get("facets")
    if facets is None and not cfg.get("no_facet"):
        first = _page(cfg, {}, "", 0)
        facets = find_spain_facet(first.get("facets"))
    terms = [""] if facets else TERMS_NO_FACET
    out, seen = [], set()
    for term in terms:
        offset, total = 0, None
        limit = 600 if facets else 100
        while total is None or offset < total:
            data = _page(cfg, facets, term, offset)
            if total is None:
                total = min(int(data.get("total") or 0), limit)
            posts = data.get("jobPostings") or []
            if not posts:
                break
            for p in posts:
                path = p.get("externalPath")
                if not path or path in seen:
                    continue
                seen.add(path)
                posted, posted_text = parse_posted(p.get("postedOn"))
                req = (p.get("bulletFields") or [path.rsplit("_", 1)[-1]])[0]
                title = p.get("title", "").strip()
                out.append({
                    "uid": f"{cfg['name']}|{req}",
                    "company": brand_of(cfg, title),
                    "title": title,
                    "location": p.get("locationsText", ""),
                    "url": f"https://{cfg['host']}/en-US/{cfg['site']}{path}",
                    "posted": posted, "postedText": posted_text,
                    "_detail": _api(cfg) + path,
                    "_spain_facet": bool(facets),
                })
            offset += 20
    return out


def fetch_detail(cfg, item):
    data = http.get_json(item["_detail"])
    info = data.get("jobPostingInfo") or {}
    text = re.sub(r"<[^>]+>", " ", info.get("jobDescription") or "")
    end = info.get("endDate") or None  # algunas empresas publican fecha de cierre
    return {
        "text": text,
        "deadline": end[:10] if end else None,
        "location": " ".join(filter(None, [info.get("location"), *(info.get("additionalLocations") or [])])),
        "start": (info.get("startDate") or "")[:7] or None,
    }
