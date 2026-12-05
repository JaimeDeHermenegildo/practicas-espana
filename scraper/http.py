"""Conexiones a internet: un único sitio con cabeceras, esperas y reintentos."""
import time

import requests

USER_AGENT = (
    "PracticasEspanaBot/1.0 (+proyecto de estudiantes que avisa de prácticas; "
    "contacto en el repositorio de GitHub)"
)

_session = requests.Session()
_session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"})

PAUSE_SECONDS = 1.0  # pausa entre peticiones para no sobrecargar ninguna web


def _request(method, url, **kw):
    kw.setdefault("timeout", 30)
    last = None
    for attempt in range(3):
        try:
            r = _session.request(method, url, **kw)
            time.sleep(PAUSE_SECONDS)
            if r.status_code in (429, 500, 502, 503, 504):
                last = RuntimeError(f"HTTP {r.status_code} en {url}")
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            last = e
            time.sleep(5 * (attempt + 1))
    raise last


def get_json(url, **kw):
    return _request("GET", url, headers={"Accept": "application/json"}, **kw).json()


def post_json(url, body, **kw):
    return _request("POST", url, json=body, headers={"Accept": "application/json", "Content-Type": "application/json"}, **kw).json()


def get_html(url, **kw):
    return _request("GET", url, **kw).text
