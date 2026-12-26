"""Configuración: qué portales de empleo se leen directamente y cómo.

La LISTA DE EMPRESAS (con su clasificación Bulge Bracket / Elite Boutique / Boutique / SME)
está en el Excel empresas.xlsx. Aquí solo se indica, para las empresas que lo tienen,
el portal de empleo que el robot sabe leer directamente. El resto de empresas del Excel
se cubren con:
  - el descubrimiento automático (Greenhouse, Lever, SmartRecruiters, Workable, Ashby, Recruitee) y
  - Adzuna (si has puesto las claves en GitHub).

"verificado": False = portal deducido pero aún no comprobado en directo; si falla,
el informe de la ejecución lo dirá y no pasa nada más.
"""

# Palabras con las que se busca en los portales que tienen buscador
SEARCH_TERMS = [
    "intern", "internship", "summer", "off-cycle", "graduate", "trainee",
    "becas", "beca", "prácticas", "practicas", "placement",
]

COMPANIES = [
    {"name": "Banco Santander", "source": "workday",
     "host": "santander.wd3.myworkdayjobs.com", "tenant": "santander", "site": "SantanderCareers"},
    {"name": "BBVA", "source": "workday",
     "host": "bbva.wd3.myworkdayjobs.com", "tenant": "bbva", "site": "BBVA"},
    {"name": "Deutsche Bank", "source": "workday",
     "host": "db.wd3.myworkdayjobs.com", "tenant": "db", "site": "DBWebSite"},
    {"name": "Citi", "source": "workday",
     "host": "citi.wd5.myworkdayjobs.com", "tenant": "citi", "site": "2"},
    # Marsh McLennan: un solo portal para Marsh, Mercer y Oliver Wyman (la marca va en el título)
    {"name": "Marsh McLennan", "source": "workday",
     "host": "mmc.wd1.myworkdayjobs.com", "tenant": "mmc", "site": "MMC",
     "brands": {"oliver wyman": "Oliver Wyman", "mercer": "Mercer", "marsh": "Marsh"}, "default_brand": "Marsh"},
    {"name": "BlackRock", "source": "workday", "verificado": False,
     "host": "blackrock.wd1.myworkdayjobs.com", "tenant": "blackrock", "site": "BlackRock_Professional"},
    {"name": "Blackstone", "source": "workday", "verificado": False,
     "host": "blackstone.wd1.myworkdayjobs.com", "tenant": "blackstone", "site": "Blackstone_Careers"},
    {"name": "JLL", "source": "workday", "verificado": False,
     "host": "jll.wd1.myworkdayjobs.com", "tenant": "jll", "site": "jllcareers"},
    {"name": "ING", "source": "workday", "verificado": False,
     "host": "ing.wd3.myworkdayjobs.com", "tenant": "ing", "site": "ICSGBLCOR"},
    {"name": "Salesforce", "source": "workday", "verificado": False,
     "host": "salesforce.wd12.myworkdayjobs.com", "tenant": "salesforce", "site": "External_Career_Site"},
    {"name": "Dell Technologies", "source": "workday", "verificado": False,
     "host": "dell.wd1.myworkdayjobs.com", "tenant": "dell", "site": "External"},
    {"name": "HP", "source": "workday", "verificado": False,
     "host": "hp.wd5.myworkdayjobs.com", "tenant": "hp", "site": "ExternalCareerSite"},
    {"name": "J.P. Morgan", "source": "oracle",
     "host": "jpmc.fa.oraclecloud.com", "site": "CX_1001",
     "keywords": ["Madrid", "Spain", "Barcelona"],
     "public_url": "https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/job/{id}/"},
    {"name": "Goldman Sachs", "source": "oracle",
     "host": "hdpc.fa.us2.oraclecloud.com", "site": "LateralHiring",
     "keywords": ["Madrid"],
     "public_url": "https://higher.gs.com/roles/{id}"},
    {"name": "Lazard", "source": "oracle",
     "host": "icbpjb.fa.ocs.oraclecloud.com", "site": "LazardStudentCareers",
     "keywords": ["Madrid", "Spain"],
     "public_url": "https://icbpjb.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/LazardStudentCareers/job/{id}"},
    {"name": "KPMG", "source": "successfactors",
     "base": "https://carreras.kpmg.es"},
    {"name": "EY", "source": "successfactors",
     "base": "https://careers.ey.com/ey", "link": "https://careers.ey.com",
     "queries": ["prácticas", "intern", "becas", "off-cycle"], "extra": "&locationsearch=Spain"},
    {"name": "Evercore", "source": "smartrecruiters", "slug": "Wiser", "title_filter": "Evercore"},
    {"name": "BNP Paribas", "source": "bnp",
     "base": "https://group.bnpparibas/en/careers/all-job-offers/spain"},
]

# Texto que se muestra cuando la firma no publica fecha de cierre
DEADLINE_NOTES = {
    "Goldman Sachs": "Sin fecha: revisión continua (rolling)",
    "J.P. Morgan": "Sin fecha: cierra al cubrirse las plazas",
    "Citi": "Sin fecha: revisión continua (rolling)",
    "Rothschild & Co": "Sin fecha: «lo antes posible» (rolling)",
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
    "Morgan Stanley": {"cv": "Sí", "cover": "Sí", "video": "No indicado", "tests": "No indicado",
        "steps": ["Solicitud online con CV y carta de presentación, ambos en inglés", "Entrevistas con el equipo"],
        "src": "oficial", "srcNote": "Las ofertas de Morgan Stanley en Madrid piden solo CV y carta, en inglés."},
    "Rothschild & Co": {"cv": "Sí", "cover": "No indicado", "video": "No indicado", "tests": "No indicado",
        "steps": ["Solicitud online en su portal de candidatos", "Entrevistas con el equipo de Madrid"],
        "src": "oficial", "srcNote": "La oferta no detalla el proceso; revisa el formulario al inscribirte."},
    "McKinsey & Company": {"cv": "Sí", "cover": "No", "video": "No", "tests": "McKinsey Solve (juego online)",
        "steps": ["Solicitud online con CV", "Prueba online McKinsey Solve", "Entrevistas de caso + entrevista personal (PEI)"],
        "src": "mixta", "srcNote": "McKinsey describe la prueba Solve y las entrevistas en su web; el orden, según candidatos."},
    "Roland Berger": {"cv": "Sí", "cover": "Sí", "video": "No indicado", "tests": "No indicado",
        "steps": ["Solicitud online con CV, carta de presentación y expediente académico", "Entrevistas con consultores (casos)"],
        "src": "mixta", "srcNote": "La carta y el expediente los pide la oferta; las entrevistas de caso, según candidatos."},
    "Oliver Wyman": {"cv": "Sí", "cover": "Sí", "video": "No indicado", "tests": "Según oficina",
        "steps": ["Solicitud con CV, carta y expediente académico", "Prueba online (según oficina)", "Entrevistas de caso"],
        "src": "mixta", "srcNote": "CV, carta y expediente los pide la oferta; prueba y casos, según candidatos."},
    "Alantra": {"cv": "Sí", "cover": "Sí", "video": "No indicado", "tests": "No indicado",
        "steps": ["Solicitud con CV y carta de motivación", "Entrevistas con el equipo (respuesta en unas dos semanas)"],
        "src": "oficial", "srcNote": "Descrito en las ofertas de prácticas de Alantra en Madrid."},
}

# Máximo de páginas de detalle que se abren por ejecución (para ser respetuosos con las webs)
MAX_DETAIL_FETCHES = 60

# Descubrimiento automático de portales (Greenhouse, Lever…): peticiones máximas por ejecución
DISCOVERY_BUDGET = 120
# Días hasta volver a probar una empresa en la que no se encontró portal
DISCOVERY_RETRY_DAYS = 30
