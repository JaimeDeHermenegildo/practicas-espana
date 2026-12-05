"""Configuración: qué empresas se revisan y cómo.

Para añadir una empresa nueva basta con añadir un bloque a COMPANIES
usando uno de los tipos de fuente que ya existen (workday, oracle,
successfactors, bnp).
"""

# Identificador interno que Workday usa para "España" (es el mismo en todas las empresas)
SPAIN_WORKDAY_ID = "bd34c524a6a04ae6915f5d96fa086199"

# Palabras con las que se busca en los portales que tienen buscador
SEARCH_TERMS = [
    "intern", "internship", "summer", "off-cycle", "graduate", "trainee",
    "becas", "beca", "prácticas", "practicas", "placement", "practice programme",
]

COMPANIES = [
    {"name": "Banco Santander", "source": "workday",
     "host": "santander.wd3.myworkdayjobs.com", "tenant": "santander", "site": "SantanderCareers",
     "facets": {"locationCountry": [SPAIN_WORKDAY_ID]}},
    {"name": "BBVA", "source": "workday",
     "host": "bbva.wd3.myworkdayjobs.com", "tenant": "bbva", "site": "BBVA",
     "facets": None},  # sin filtro de país: se filtra por ciudad española
    {"name": "Deutsche Bank", "source": "workday",
     "host": "db.wd3.myworkdayjobs.com", "tenant": "db", "site": "DBWebSite",
     "facets": {"Country": [SPAIN_WORKDAY_ID]}},
    {"name": "Citi", "source": "workday",
     "host": "citi.wd5.myworkdayjobs.com", "tenant": "citi", "site": "2",
     "facets": None},
    {"name": "J.P. Morgan", "source": "oracle",
     "host": "jpmc.fa.oraclecloud.com", "site": "CX_1001",
     "keywords": ["Madrid", "Spain", "Barcelona"],
     "public_url": "https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/job/{id}/"},
    {"name": "Goldman Sachs", "source": "oracle",
     "host": "hdpc.fa.us2.oraclecloud.com", "site": "LateralHiring",
     "keywords": ["Madrid"],
     "public_url": "https://higher.gs.com/roles/{id}"},
    {"name": "KPMG", "source": "successfactors",
     "base": "https://carreras.kpmg.es"},
    {"name": "BNP Paribas", "source": "bnp",
     "base": "https://group.bnpparibas/en/careers/all-job-offers/spain"},
    # Fase 2: todavía sin recolector automático
    {"name": "HSBC", "source": "pending"},
    {"name": "Société Générale", "source": "pending"},
]

# Texto que se muestra cuando la firma no publica fecha de cierre
DEADLINE_NOTES = {
    "Goldman Sachs": "Sin fecha: revisión continua (rolling)",
    "J.P. Morgan": "Sin fecha: cierra al cubrirse las plazas",
    "Citi": "Sin fecha: revisión continua (rolling)",
}

# Proceso de selección por firma (se muestra en cada oferta).
# src: "oficial" = lo describe la propia firma; "candidatos" = guías y testimonios; "mixta" = ambos.
PROCESS = {
    "Goldman Sachs": {"cv": "Sí", "cover": "Opcional", "video": "HireVue", "tests": "No (solo ingeniería: HackerRank)",
        "steps": ["Solicitud online con CV", "Vídeo-entrevista grabada (HireVue), unos 30 min", "Superday: de 2 a 5 entrevistas finales"],
        "src": "oficial", "srcNote": "Web de Goldman Sachs (Students › Prepare). Carta: opcional según guías de candidatos."},
    "J.P. Morgan": {"cv": "Sí", "cover": "No", "video": "HireVue", "tests": "A veces (según puesto)",
        "steps": ["Solicitud online con CV y preguntas de motivación", "Vídeo-entrevista grabada (HireVue)", "Entrevistas finales o assessment centre"],
        "src": "candidatos", "srcNote": "Guías y testimonios de candidatos; J.P. Morgan no publica el detalle por oficina."},
    "Citi": {"cv": "Sí", "cover": "No", "video": "HireVue", "tests": "Encuesta de habilidades (Plum)",
        "steps": ["Solicitud online con CV y preguntas de motivación", "Encuesta de habilidades online (Plum)", "Vídeo-entrevista grabada", "Superday / entrevistas finales"],
        "src": "mixta", "srcNote": "La encuesta de habilidades la indica Citi en su web; el resto, según guías de candidatos."},
    "Deutsche Bank": {"cv": "Sí", "cover": "A veces", "video": "Vídeo grabado", "tests": "Situacional + razonamiento",
        "steps": ["Solicitud online con CV", "Tests online (situacional y razonamiento)", "Vídeo-entrevista grabada", "Entrevista final (teléfono o presencial)"],
        "src": "mixta", "srcNote": "Los tests online los indica Deutsche Bank; vídeo y carta, según candidatos."},
    "KPMG": {"cv": "Sí", "cover": "No", "video": "No", "tests": "Inglés + psicotécnico",
        "steps": ["Filtro de CV", "Llamada telefónica + test online de inglés y psicotécnico", "Dinámica de grupo", "Entrevista con el área"],
        "src": "oficial", "srcNote": "Preguntas frecuentes de KPMG España sobre sus programas de prácticas."},
    "BNP Paribas": {"cv": "Sí", "cover": "No", "video": "No", "tests": "No mencionados",
        "steps": ["Revisión de CV", "Entrevista inicial con RR. HH.", "Entrevistas con el área de negocio", "Comunicación del resultado"],
        "src": "oficial", "srcNote": "Descrito en cada oferta de BNP Paribas."},
    "BBVA": {"cv": "Sí", "cover": "No", "video": "No", "tests": "Lógica, numérico e inglés",
        "steps": ["Solicitud online con CV", "Tests online (lógica, numérico, inglés)", "Prueba en equipo o entrevista con RR. HH.", "Entrevista con el área"],
        "src": "candidatos", "srcNote": "Según testimonios de candidatos; BBVA no publica el proceso de sus becas."},
    "Banco Santander": {"cv": "Sí", "cover": "No", "video": "Según programa", "tests": "Según programa",
        "steps": ["Solicitud online con CV", "Pruebas y entrevistas según el programa"],
        "src": "candidatos", "srcNote": "Santander no publica un proceso único; revisa la oferta."},
}

# Máximo de páginas de detalle que se abren por ejecución (para ser respetuosos con las webs)
MAX_DETAIL_FETCHES = 60
