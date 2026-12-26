from . import adzuna, bnp, oracle, publicos, successfactors, workday

SOURCES = {"workday": workday, "oracle": oracle, "successfactors": successfactors, "bnp": bnp,
           "publicos": publicos, "adzuna": adzuna, **{k: publicos for k in publicos.KINDS}}
