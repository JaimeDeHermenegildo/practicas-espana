"""Portales SAP SuccessFactors "Career Site" (KPMG España: carreras.kpmg.es; EY: careers.ey.com).

Opciones de configuración:
  base     raíz del portal (donde está /search/)
  link     raíz para completar los enlaces relativos (por defecto, la misma que base)
  queries  búsquedas que se lanzan (por defecto una sola, vacía: todo el portal)
  extra    parámetros añadidos a cada búsqueda (p. ej. "&locationsearch=Spain")
"""
from urllib.parse import quote
import re
from datetime import date

from bs4 import BeautifulSoup

from .. import http
from ..classify import MONTHS, norm

PAGE = 25


def parse_date(text):
    """'3 dic 2026' / 'Dec 3, 2026' -> '2026-12-03'."""
    t = norm(text).replace(".", "")
    m = re.search(r"(\d{1,2})\s+([a-z]+)\s+(\d{4})", t)
    if m and m.group(2)[:3] in {k[:3] for k in MONTHS}:
        mon = next(v for k, v in MONTHS.items() if k[:3] == m.group(2)[:3])
        return date(int(m.group(3)), mon, int(m.group(1))).isoformat()
    m = re.search(r"([a-z]+)\s+(\d{1,2}),?\s+(\d{4})", t)
    if m and m.group(1)[:3] in {k[:3] for k in MONTHS}:
        mon = next(v for k, v in MONTHS.items() if k[:3] == m.group(1)[:3])
        return date(int(m.group(3)), mon, int(m.group(2))).isoformat()
    return None


def parse_page(html, base):
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("tr.data-row") or []
    out = []
    for row in rows:
        a = row.select_one("a.jobTitle-link") or row.select_one("a[href*='/job/']")
        if not a:
            continue
        href = a.get("href", "")
        m = re.search(r"/(\d{6,})/?$", href)
        loc = row.select_one(".jobLocation")
        dt = row.select_one(".jobDate")
        out.append({
            "id": m.group(1) if m else href,
            "title": a.get_text(" ", strip=True),
            "url": href if href.startswith("http") else base + href,
            "location": loc.get_text(" ", strip=True) if loc else "",
            "posted": parse_date(dt.get_text(" ", strip=True)) if dt else None,
        })
    return out


def fetch_list(cfg):
    base = cfg["base"].rstrip("/")
    link = cfg.get("link", base).rstrip("/")
    out, seen = [], set()
    for q in cfg.get("queries", [""]):
        start = 0
        while start < 1000:
            html = http.get_html(f"{base}/search/?q={quote(q)}{cfg.get('extra', '')}"
                                 f"&sortColumn=referencedate&sortDirection=desc&startrow={start}")
            rows = parse_page(html, link)
            new = [r for r in rows if r["id"] not in seen]
            if not new:
                break
            for r in new:
                seen.add(r["id"])
                out.append({
                    "uid": f"{cfg['name']}|{r['id']}", "company": cfg["name"], "title": r["title"],
                    "location": r["location"], "url": r["url"], "posted": r["posted"], "postedText": None,
                    "_detail": r["url"],
                })
            start += PAGE
    return out


def fetch_detail(cfg, item):
    html = http.get_html(item["_detail"])
    text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    return {"text": text}
