"""Portales Workday (Santander, BBVA, Deutsche Bank, Citi…).

Workday tiene detrás de cada portal una API JSON pública (la misma que usa
la propia página): POST /wday/cxs/<tenant>/<site>/jobs
"""
import re
from datetime import date, timedelta

from .. import http
from ..config import SEARCH_TERMS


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


def fetch_list(cfg):
    out, seen = [], set()
    facets = cfg.get("facets") or {}
    for term in SEARCH_TERMS:
        offset, total = 0, None
        while total is None or offset < total:
            body = {"appliedFacets": facets, "limit": 20, "offset": offset, "searchText": term}
            data = http.post_json(_api(cfg) + "/jobs", body)
            if total is None:
                total = min(int(data.get("total") or 0), 200)  # como mucho 200 resultados por término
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
                out.append({
                    "uid": f"{cfg['name']}|{req}",
                    "company": cfg["name"],
                    "title": p.get("title", "").strip(),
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
