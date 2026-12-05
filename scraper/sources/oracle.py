"""Portales Oracle Recruiting Cloud (J.P. Morgan, Goldman Sachs).

Usan una API REST pública: /hcmRestApi/resources/latest/recruitingCEJobRequisitions
"""
from urllib.parse import quote

from .. import http


def _search_url(cfg, keyword, offset):
    finder = (f'findReqs;siteNumber={cfg["site"]},keyword="{keyword}",'
              f'limit=50,offset={offset},sortBy=POSTING_DATES_DESC')
    return (f'https://{cfg["host"]}/hcmRestApi/resources/latest/recruitingCEJobRequisitions'
            f'?onlyData=true&expand=requisitionList.secondaryLocations&finder={quote(finder, safe="=;,")}')


def fetch_list(cfg):
    out, seen = [], set()
    for kw in cfg.get("keywords", ["Madrid"]):
        offset = 0
        while offset < 300:
            data = http.get_json(_search_url(cfg, kw, offset))
            block = (data.get("items") or [{}])[0]
            reqs = block.get("requisitionList") or []
            for r in reqs:
                rid = str(r.get("Id"))
                if rid in seen:
                    continue
                seen.add(rid)
                country = (r.get("PrimaryLocationCountry") or "").upper()
                location = r.get("PrimaryLocation") or ""
                if country and country != "ES" and "spain" not in location.lower():
                    continue
                out.append({
                    "uid": f"{cfg['name']}|{rid}",
                    "company": cfg["name"],
                    "title": (r.get("Title") or "").strip(),
                    "location": location or "Spain",
                    "url": cfg["public_url"].format(id=rid),
                    "posted": (r.get("PostedDate") or "")[:10] or None,
                    "postedText": None,
                    "_detail": None,
                })
            if len(reqs) < 50:
                break
            offset += 50
    return out


def fetch_detail(cfg, item):
    return {}
