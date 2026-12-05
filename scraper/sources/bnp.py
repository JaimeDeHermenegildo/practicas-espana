"""Web de empleo de BNP Paribas (group.bnpparibas), listado de España."""
import re

from bs4 import BeautifulSoup

from .. import http

ROOT = "https://group.bnpparibas"


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.select("a[href*='/careers/job-offer/']"):
        href = a.get("href", "")
        slug = href.rstrip("/").rsplit("/", 1)[-1]
        title_el = a.select_one("h3, h2, .title, .card-title") or a
        title = re.sub(r"^(Apply now|Trainee / Internship|Postuler)\s*", "", title_el.get_text(" ", strip=True)).strip()
        card = a.find_parent(["article", "li", "div"]) or a
        out.append({"slug": slug, "title": title, "url": href if href.startswith("http") else ROOT + href,
                    "card": card.get_text(" ", strip=True)})
    return out


def fetch_list(cfg):
    out, seen = [], set()
    for page in range(1, 40):
        html = http.get_html(f"{cfg['base']}?page={page}")
        rows = [r for r in parse_page(html) if r["slug"] not in seen]
        if not rows:
            break
        for r in rows:
            seen.add(r["slug"])
            out.append({
                "uid": f"{cfg['name']}|{r['slug']}", "company": cfg["name"], "title": r["title"],
                "location": r["card"], "url": r["url"], "posted": None, "postedText": None, "_detail": r["url"],
            })
    return out


def fetch_detail(cfg, item):
    html = http.get_html(item["_detail"])
    text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    filled = bool(re.search(r"already filled|ya está cubierta|déjà pourvue", text, re.I))
    m = re.search(r"(?:Last update|Mise à jour le|Última actualización)\s*(\d{2})\.(\d{2})\.(\d{4})", text)
    updated = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
    return {"text": text, "filled": filled, "posted": updated, "updated": True}
