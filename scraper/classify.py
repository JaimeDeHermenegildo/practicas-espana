"""Reglas que deciden si una oferta es de prácticas y cómo se clasifica.

Si ves una oferta mal clasificada en la web, el arreglo casi siempre
está aquí: añade o mueve una palabra clave en la lista correspondiente.
"""
import re
import unicodedata


def norm(s):
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s.lower()).strip()


# ---------- ¿Es una práctica / programa para estudiantes? ----------
INTERN_PATTERNS = [
    r"\bintern\b", r"\binterns\b", r"internship", r"\bpracticas\b", r"\bbeca\b", r"\bbecas\b", r"becari[oa]",
    r"trainee", r"off[- ]?cycle", r"offcycle", r"summer", r"seasonal", r"placement",
    r"professional practice", r"rocket program", r"tech program", r"graduate program",
    r"spring (week|insight|into)", r"insight (week|program)", r"full[- ]time analyst",
    r"analyst program", r"advisor program", r"new generation program", r"future talent", r"\bstage\b",
    r"\bgraduate (20\d\d|programme)\b", r"glow ?up", r"long[- ]term internship", r"\bbecario", r"\bpasantia",
]
EXCLUDE_PATTERNS = [r"internal audit (senior|manager|director)", r"\bsenior\b", r"\bdirector\b", r"\bvice president\b", r"\bhead of\b"]


def is_internship(title):
    t = norm(title)
    if any(re.search(p, t) for p in EXCLUDE_PATTERNS):
        return False
    return any(re.search(p, t) for p in INTERN_PATTERNS)


# ---------- Tipo de práctica ----------
def type_of(title):
    t = norm(title)
    if "summer" in t:
        return "Summer internship"
    if re.search(r"off[- ]?cycle|offcycle|seasonal|placement|professional practice|long[- ]term internship|winter internship", t):
        return "Off-cycle"
    if re.search(r"spring|insight", t):
        return "Spring week / insight"
    if re.search(r"practicas|\bbeca|becari|trainee|\bintern\b|internship|\bstage\b", t):
        return "Prácticas / beca"
    if re.search(r"graduate|full[- ]time|analyst program|advisor program|new generation", t):
        return "Graduate programme"
    return "Prácticas / beca"


# ---------- Área (el orden importa: la primera regla que encaja gana) ----------
AREA_RULES = [
    ("Tecnología y datos", [r"auditoria tecnologica", r"\bsap\b", r"ciber", r"cyber", r"itam", r"microsoft", r"data engineer", r"i\+d"]),
    ("Personas (RR. HH.)", [r"wellbeing", r"riesgos laborales", r"talent", r"people", r"recursos humanos", r"rrhh", r"nomina", r"\bhr\b"]),
    ("Marketing y comunicación", [r"marketing", r"comunicacion", r"diseno", r"communication"]),
    ("Auditoría", [r"auditor", r"\baudit\b"]),
    ("Real estate", [r"real estate", r"inmobiliari", r"leasing", r"premises"]),
    ("Private equity y VC", [r"private equity", r"venture capital", r"\bprivate capital\b"]),
    ("Investment Banking", [r"m&a", r"corporate finance", r"investment banking", r"\bibcm\b", r"\bdcm\b", r"\becm\b",
                            r"leveraged", r"capital markets", r"\bibd\b", r"\bfig\b", r"advisory"]),
    ("Global Markets", [r"global markets", r"\bmarkets\b", r"sales (and|&) trading", r"trading", r"debt markets"]),
    ("Corporate banking", [r"corporate banking", r"commercial banking", r"transaction banking", r"\bgtb\b", r"coverage", r"cash management"]),
    ("Wealth management", [r"wealth", r"private bank", r"asset management", r"investment management"]),
    ("Fiscal", [r"fiscal", r"\btax\b"]),
    ("Contabilidad", [r"contabil", r"accounting", r"controlling"]),
    ("Legal", [r"abogad", r"\blegal\b", r"juridic"]),
    ("Riesgos y compliance", [r"forensic", r"\bgrc\b", r"governance, risk", r"compliance", r"riesgo", r"\brisk\b", r"blanqueo",
                              r"\bkyc\b", r"\bopc\b", r"seguridad financiera"]),
    ("Consultoría", [r"consultor", r"consulting", r"strategy", r"estrategia", r"sostenib", r"o&c"]),
    ("Tecnología y datos", [r"\bdata\b", r"datos", r"\bia\b", r"\bai\b", r"inteligencia artificial", r"tecnolog", r"technolog",
                            r"software", r"developer", r"engineer", r"\bit\b"]),
    ("Operaciones", [r"reclamaciones", r"operations", r"operaciones", r"back office"]),
]


def area_of(title):
    t = norm(title)
    for area, pats in AREA_RULES:
        if any(re.search(p, t) for p in pats):
            return area
    return "Varias áreas"


# ---------- Ciudad (solo España) ----------
CITIES = {
    "madrid": "Madrid", "boadilla": "Madrid", "pozuelo": "Madrid", "alcobendas": "Madrid", "las rozas": "Madrid",
    "barcelona": "Barcelona", "hospitalet": "Barcelona", "sabadell": "Sabadell", "bilbao": "Bilbao", "valencia": "Valencia",
    "sevilla": "Sevilla", "seville": "Sevilla", "malaga": "Málaga", "zaragoza": "Zaragoza", "coruna": "A Coruña",
    "vigo": "Vigo", "girona": "Girona", "palma": "Palma", "tenerife": "Santa Cruz de Tenerife", "canarias": "Santa Cruz de Tenerife",
    "las palmas": "Las Palmas", "santander": "Santander", "alicante": "Alicante", "murcia": "Murcia", "valladolid": "Valladolid",
    "oviedo": "Oviedo", "pamplona": "Pamplona", "san sebastian": "San Sebastián", "vitoria": "Vitoria", "castellon": "Castellón",
    "spain": "España", "espana": "España",
}
NOT_SPAIN = ["santander consumer", "mexico", "ciudad de mexico", "london", "new york", "valencia, venezuela"]


def city_of(title, location):
    """Devuelve la ciudad española o None si la oferta no es en España."""
    loc = norm(location)
    if any(x in loc for x in NOT_SPAIN[1:]):
        return None
    for text in (norm(title), loc):
        for key, city in CITIES.items():
            if re.search(r"\b" + re.escape(key) + r"\b", text) and city != "España":
                if key == "santander" and "santander" in norm(title) and text == norm(title):
                    continue  # "Santander" en el título suele ser el banco, no la ciudad
                return city
    if "spain" in loc or "espana" in loc:
        return "España"
    return None


# ---------- Remuneración y fechas leídas del texto de la oferta ----------
def pay_from_text(text):
    t = text or ""
    m = re.search(r"(\d{1,3}(?:[.,]\d{3})+|\d{3,6})\s*(?:€|eur)[^.\n]{0,40}", t, re.I) or \
        re.search(r"€\s*(\d{1,3}(?:[.,]\d{3})+|\d{3,6})[^.\n]{0,40}", t, re.I)
    if m:
        return "Salario publicado", m.group(0).strip()[:80]
    if re.search(r"remunerad|paid internship|stipend|ayuda al estudio|bolsa de ayuda", t, re.I):
        return "Remunerada (sin cifra)", None
    return "No publicada", None


MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
          "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
          "september": 9, "october": 10, "november": 11, "december": 12,
          "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}


def start_from_title(title):
    t = norm(title)
    m = re.search(r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|"
                  r"january|february|march|april|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)"
                  r"[\s\-–]+(?:\w+[\s\-–]+)?(20\d\d)", t)
    if m:
        return f"{m.group(2)}-{MONTHS[m.group(1)]:02d}"
    m = re.search(r"\b(20\d\d)\b", t)
    return m.group(1) if m else None


def category_fields(item):
    """Campos derivados que necesita la web."""
    item["area"] = area_of(item["title"])
    item["type"] = type_of(item["title"])
    if not item.get("start"):
        item["start"] = start_from_title(item["title"])
    return item
