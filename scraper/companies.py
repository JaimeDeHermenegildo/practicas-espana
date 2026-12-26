"""Lista de empresas: se lee del Excel empresas.xlsx (raíz del repositorio).

Cada hoja es un área (Finanzas, Consultoría, Auditoría, Tecnología, Contabilidad y fiscal)
con las columnas: Nº | Empresa | Tipo de firma / subsector | Clasificación | Sede en España.

Para añadir o quitar empresas basta con editar el Excel y volver a subirlo a GitHub.
"""
import re
from pathlib import Path

from openpyxl import load_workbook

from .classify import norm

ROOT = Path(__file__).resolve().parent.parent
EXCEL = ROOT / "empresas.xlsx"

TIERS = ["Bulge Bracket", "Elite Boutique", "Boutique", "SME"]
SECTORS = ["Finanzas", "Consultoría", "Auditoría", "Tecnología", "Contabilidad y fiscal"]

# Palabras que no distinguen a una empresa de otra al comparar nombres
STOP = {"s", "a", "sa", "sl", "slu", "sau", "slp", "sociedad", "limitada", "anonima", "the", "de", "del", "la", "el", "y",
        "and", "co", "&", "spain", "espana", "iberia", "iberica", "group", "grupo", "inc", "ltd", "llp", "plc", "ag",
        "gmbh", "sas", "nv", "bv", "holding", "holdings", "international", "internacional", "europe", "global"}
# Nombres tan genéricos que solo cuentan si coinciden exactamente
# Palabras que pueden seguir a unas siglas sin cambiar de empresa ("BDO Auditores", "EY Abogados"…)
SUFFIX_OK = {"auditores", "auditoria", "abogados", "advisory", "consulting", "consultores", "consultoria", "servicios",
             "services", "financial", "asesores", "tax", "legal", "technology", "technologies", "tecnologia", "bank",
             "banco", "securities", "sucursal", "en", "corporate", "finance", "transaction", "assurance", "gestion"}
GENERIC = {"consultores", "consultoria", "consulting", "gestion", "asesores", "auditores", "empresas", "partners",
           "capital", "management", "servicios", "asesoria", "economics", "advisory", "forward", "audit"}


def key(name):
    """Forma normalizada de un nombre para compararlo con otros."""
    words = re.findall(r"[a-z0-9+]+", norm(name).replace("&", " "))
    return " ".join(w for w in words if w not in STOP)


def aliases_of(name):
    """'Boston Consulting Group (BCG)' -> {'boston consulting group', 'bcg'}; 'Indra / Minsait' -> {'indra', 'minsait'}."""
    out = {key(name)}
    inside = re.findall(r"\(([^)]+)\)", name)
    base = re.sub(r"\([^)]*\)", " ", name)
    out.add(key(base))
    out.update(key(x) for x in inside)
    for part in re.split(r"\s+/\s+", base):
        out.add(key(part))
    return {a for a in out if a}


def load(path=EXCEL):
    """Devuelve {nombre: {"name", "tier", "sectors", "subsector", "hq", "aliases"}} en el orden del Excel."""
    wb = load_workbook(path, read_only=True, data_only=True)
    out = {}
    for sheet in SECTORS:
        if sheet not in wb.sheetnames:
            continue
        for row in wb[sheet].iter_rows(min_row=2, values_only=True):
            if not row or len(row) < 4 or not row[1]:
                continue
            name = str(row[1]).strip()
            tier = str(row[3] or "").strip()
            tier = tier if tier in TIERS else "SME"
            c = out.setdefault(name, {"name": name, "tier": tier, "sectors": [], "subsector": str(row[2] or ""),
                                      "hq": str(row[4] or "") if len(row) > 4 else "", "aliases": aliases_of(name)})
            if sheet not in c["sectors"]:
                c["sectors"].append(sheet)
            if TIERS.index(tier) < TIERS.index(c["tier"]):
                c["tier"] = tier
    return out


class Matcher:
    """Reconoce el nombre de una empresa del Excel dentro de un nombre de empresa externo (p. ej. de Adzuna)."""

    def __init__(self, companies):
        self.exact = {}
        for c in companies.values():
            for a in c["aliases"]:
                self.exact.setdefault(a, c["name"])
                self.exact.setdefault(a.replace(" ", ""), c["name"])
        # Para coincidencias por prefijo: solo nombres distintivos (no genéricos y de 5+ letras)
        self.prefix = sorted(
            ((a, n) for a, n in self.exact.items()
             if " " in a.strip() or len(a) >= 5
             if len(a.replace(" ", "")) >= 5 and not set(a.split()) <= GENERIC),
            key=lambda x: -len(x[0]))

    def find(self, external):
        k = key(external)
        if not k:
            return None
        if k in self.exact:
            return self.exact[k]
        if k.replace(" ", "") in self.exact:
            return self.exact[k.replace(" ", "")]
        words = k.split()
        if len(words) > 1 and words[0] in self.exact and set(words[1:]) <= SUFFIX_OK:
            return self.exact[words[0]]
        for a, n in self.prefix:
            if " " in a and (k.startswith(a + " ") or k == a):
                return n
            if " " not in a and k.split()[0] == a:
                return n
        return None
