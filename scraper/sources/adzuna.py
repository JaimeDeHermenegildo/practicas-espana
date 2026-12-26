"""Adzuna: buscador de empleo con API oficial y gratuita (developer.adzuna.com).

Sirve para la «cola larga»: empresas pequeñas o medianas del Excel que no tienen un
portal de empleo que el robot pueda leer directamente. Se descargan las ofertas de
prácticas recientes de España y se quedan solo las de empresas del Excel.

Necesita dos secretos en GitHub (Settings › Secrets and variables › Actions):
  ADZUNA_APP_ID   y   ADZUNA_APP_KEY
Sin ellos, esta fuente simplemente no se usa.

Límites gratuitos de Adzuna: por eso solo se consulta cada ADZUNA_EVERY_HOURS horas.
"""
import os
import re
from urllib.parse import urlencode

from .. import http

API = "https://api.adzuna.com/v1/api/jobs/es/search/{page}"
WHAT_OR = "prácticas practicas becario becaria beca becas intern internship trainee"
PAGES = 15            # 15 x 50 = 750 ofertas por consulta
MAX_DAYS_OLD = 45
EVERY_HOURS = int(os.environ.get("ADZUNA_EVERY_HOURS", "6"))


def keys():
    return os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")


def due(now, has_previous):
    """¿Toca consultar Adzuna en esta ejecución?"""
    if os.environ.get("FORCE_ADZUNA") == "1" or not has_previous:
        return True
    return now.hour % EVERY_HOURS == 0


def fetch_ads():
    app_id, app_key = keys()
    out = []
    for page in range(1, PAGES + 1):
        q = urlencode({"app_id": app_id, "app_key": app_key, "results_per_page": 50, "what_or": WHAT_OR,
                       "max_days_old": MAX_DAYS_OLD, "sort_by": "date", "content-type": "application/json"})
        data = http.get_json(API.format(page=page) + "?" + q)
        rows = data.get("results") or []
        out.extend(rows)
        if len(rows) < 50:
            break
    return out


def to_items(ads, matcher):
    """Convierte anuncios de Adzuna en filas, solo para empresas del Excel."""
    out = []
    for a in ads:
        company = matcher.find((a.get("company") or {}).get("display_name", ""))
        if not company:
            continue
        loc = a.get("location") or {}
        pay_text = None
        if str(a.get("salary_is_predicted", "1")) == "0" and a.get("salary_min"):
            lo, hi = int(float(a["salary_min"])), int(float(a.get("salary_max") or a["salary_min"]))
            pay_text = (f"{lo:,}".replace(",", ".") + (f"–{hi:,}".replace(",", ".") if hi != lo else "")
                        + " € brutos/año (según Adzuna)")
        out.append({
            "uid": f"{company}|adzuna|{a.get('id')}",
            "company": company,
            "title": re.sub(r"<[^>]+>", "", a.get("title") or "").strip(),
            "location": " ".join([loc.get("display_name") or "", *(loc.get("area") or []), "Spain"]),
            "url": a.get("redirect_url"),
            "posted": (a.get("created") or "")[:10] or None,
            "postedText": None,
            "_text": a.get("description") or "",
            "_pay_text": pay_text,
            "_spain_facet": True,
        })
    return out
