"""Conexiones a internet: un único sitio con cabeceras, esperas y reintentos."""
import time

import requests

USER_AGENT = (
    "Mozilla/5.0 (compatible; PracticasEspanaBot/1.1; +https://github.com/; "
    "proyecto de estudiantes que avisa de prácticas)"
)

_session = requests.Session()
_session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "es-ES,es;q=0.9,en;q=0.8"})

PAUSE_SECONDS = 1.0  # pausa entre peticiones para no sobrecargar ninguna web


class HttpError(RuntimeError):
    """Error con el código HTTP en el mensaje, para que el informe diga qué ha pasado."""


def _request(method, url, retries=3, **kw):
    kw.setdefault("timeout", 30)
    last = None
    for attempt in range(retries):
        try:
            r = _session.request(method, url, **kw)
            time.sleep(PAUSE_SECONDS)
            if r.status_code in (429, 500, 502, 503, 504):
                last = HttpError(f"HTTP {r.status_code}")
                wait = r.headers.get("Retry-After")
                time.sleep(min(int(wait), 60) if wait and wait.isdigit() else 10 * (attempt + 1))
                continue
            if r.status_code >= 400:
                raise HttpError(f"HTTP {r.status_code}")
            return r
        except HttpError:
            raise
        except requests.RequestException as e:
            last = HttpError(f"{type(e).__name__}")
            time.sleep(5 * (attempt + 1))
    raise last


def _json(r):
    try:
        return r.json()
    except ValueError:
        raise HttpError("la respuesta no es JSON (¿web caída o bloqueada?)")


def get_json(url, **kw):
    return _json(_request("GET", url, headers={"Accept": "application/json"}, **kw))


def post_json(url, body, **kw):
    return _json(_request("POST", url, json=body, headers={"Accept": "application/json", "Content-Type": "application/json"}, **kw))


def get_html(url, **kw):
    return _request("GET", url, headers={"Accept": "text/html,application/xhtml+xml"}, **kw).text


def probe_json(url):
    """Una sola petición rápida; devuelve el JSON o None si no existe (para descubrir portales)."""
    try:
        r = _session.get(url, timeout=15, headers={"Accept": "application/json"})
        time.sleep(0.3)
        if r.status_code != 200:
            return None
        return r.json()
    except (requests.RequestException, ValueError):
        return None
