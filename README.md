# Prácticas en España: web que se actualiza sola

Este proyecto revisa **cada hora** las prácticas abiertas en España de las
**846 firmas** del Excel `empresas.xlsx` (finanzas, consultoría, auditoría,
tecnología y fiscal), clasificadas en **Bulge Bracket, Elite Boutique, Boutique
y SME**, y publica una web con buscador, filtros y el proceso de selección.

De dónde salen las ofertas, de más a menos fiable:
1. **Portales oficiales que el robot lee directamente** (Workday, Oracle, SuccessFactors…): Santander, BBVA, Deutsche Bank, Citi, J.P. Morgan, Goldman Sachs, Lazard, KPMG, EY, BNP Paribas, Marsh/Mercer/Oliver Wyman y otros (lista en `scraper/config.py`).
2. **Portales que el robot descubre solo** (Greenhouse, Lever, SmartRecruiters, Workable, Ashby, Recruitee): prueba unas 10 empresas en cada ejecución, empezando por las Bulge Bracket, y recuerda lo que encuentra en `docs/portales.json`.
3. **Ofertas añadidas a mano** en `data/manual.json`.
4. **Adzuna** (buscador de empleo con API oficial y gratuita) para el resto de empresas del Excel.

Todo funciona **gratis** en GitHub: no necesitas tener el ordenador encendido.

```
GitHub Actions (cada hora)  →  programa en Python lee las webs de empleo
                            →  guarda docs/data.json y genera docs/index.html
GitHub Pages                →  publica la web en https://TU-USUARIO.github.io/practicas-espana/
```

---

## Puesta en marcha (unos 15 minutos, sin programar)

### 1. Crea el repositorio
1. Entra en https://github.com con tu cuenta.
2. Arriba a la derecha pulsa **+** → **New repository**.
3. *Repository name*: `practicas-espana`.
4. Márcalo como **Public** (GitHub Pages es gratis solo con repositorios públicos).
5. Pulsa **Create repository**.

### 2. Sube los archivos
1. En la página del repositorio recién creado, pulsa **uploading an existing file**.
2. Descomprime el zip en tu ordenador y **arrastra todo el contenido de la carpeta** `practicas-alertas` (las carpetas `scraper`, `site`, `docs`, `tests` y los archivos `README.md`, `requirements.txt`, `.gitignore`) a la ventana de GitHub.
3. Abajo pulsa **Commit changes**.

> **Importante:** la carpeta `.github` empieza por punto y muchos ordenadores la ocultan, así que es fácil que no se suba. Créala a mano (paso 3).

### 3. Crea la tarea automática (el archivo `.github/workflows/actualizar.yml`)
1. En el repositorio pulsa **Add file** → **Create new file**.
2. En el nombre escribe exactamente: `.github/workflows/actualizar.yml`
   (al escribir las barras `/`, GitHub crea las carpetas solo).
3. Abre en tu ordenador el archivo `practicas-alertas/.github/workflows/actualizar.yml` con el Bloc de notas o TextEdit, copia todo su contenido y pégalo.
   (En Mac, para ver la carpeta oculta pulsa `Cmd + Shift + .` en el Finder.)
4. Pulsa **Commit changes**.

### 4. Da permiso a la tarea para guardar los datos
1. **Settings** (pestaña del repositorio) → **Actions** → **General**.
2. Baja hasta *Workflow permissions* → marca **Read and write permissions** → **Save**.

### 5. Activa la web
1. **Settings** → **Pages**.
2. *Source*: **Deploy from a branch**. *Branch*: **main** y carpeta **/docs** → **Save**.
3. En 1 o 2 minutos aparecerá arriba la dirección de tu web:
   `https://TU-USUARIO.github.io/practicas-espana/`

### 6. Lanza la primera revisión a mano
1. Pestaña **Actions** → a la izquierda **Actualizar ofertas** → botón **Run workflow** → **Run workflow**.
2. Tarda unos minutos. Si sale ✅ verde, recarga tu web: ya tiene los datos recién leídos.
3. A partir de ahí se ejecuta sola cada hora, en el minuto 7.

---

## Actualizar a la versión de 846 empresas (si ya tenías la web funcionando)

1. Sube estos archivos y carpetas a tu repositorio (**Add file › Upload files**, arrastrando; si te pregunta, reemplaza los que ya existen):
   - `empresas.xlsx`
   - las carpetas `scraper`, `site`, `tests` y `data`
   - `requirements.txt` y `README.md`
   - **No subas la carpeta `docs`**: la genera el robot.
2. El archivo de la tarea (`.github/workflows/actualizar.yml`) también cambia. Ábrelo en GitHub, pulsa el lápiz ✏️, borra todo, pega el contenido nuevo y pulsa **Commit changes**.
3. **Claves de Adzuna** (opcional, pero sin ellas las Boutique y SME casi no tendrán ofertas):
   1. Crea una cuenta gratis en **developer.adzuna.com** y entra en **Dashboard › API Keys**. Verás un **Application ID** y una **Application Key**.
   2. En tu repositorio: **Settings › Secrets and variables › Actions › New repository secret**.
   3. Crea uno llamado `ADZUNA_APP_ID` con el Application ID y otro llamado `ADZUNA_APP_KEY` con la Application Key.
   Adzuna se consulta cada 6 horas para no pasar de su límite gratuito.
4. **Actions › Actualizar ofertas › Run workflow**. La primera ejecución tarda unos 10 minutos.

## Cómo añadir o quitar empresas

Edita `empresas.xlsx` en Excel (una hoja por área; columnas Empresa, Tipo de firma / subsector, Clasificación y Sede) y vuelve a subirlo. La columna **Clasificación** debe ser exactamente `Bulge Bracket`, `Elite Boutique`, `Boutique` o `SME`. El robot la lee en cada ejecución.

Para una oferta que veas en otro sitio, añádela a `data/manual.json` copiando un bloque existente (empresa con el mismo nombre que en el Excel, título, ciudad, enlace y `hasta`, la fecha en que deja de mostrarse).

## Cómo saber si algo falla

- En **Actions**, cada ejecución muestra ✅ o ❌. Haz clic en una y luego en **Revisar las webs de empleo**: al final verás un resumen por empresa, por ejemplo:
  ```
  INFO Deutsche Bank      3 prácticas
  INFO KPMG               61 prácticas
  INFO J.P. Morgan        ERROR (HTTP 503); conservadas 1
  INFO BlackRock          ERROR (HTTP 404); conservadas 0
  INFO Glovo (greenhouse) 2 prácticas
  INFO Adzuna             37 prácticas de empresas del Excel (de 750 anuncios revisados)
  ```
- `HTTP 404` en un portal marcado como «sin verificar» en `config.py` significa que la dirección deducida no era la buena: pásame el mensaje y la corrijo.
- **Si una web falla**, el programa **no borra** sus ofertas: conserva las de la revisión anterior y lo indica en el resumen.
- **Si no encuentra ninguna oferta en total**, no toca la web, por seguridad.
- Las webs cambian a veces su diseño. Si una empresa da error varias horas seguidas, copia el mensaje de error y pídeme que adapte su lector.

## Qué hace cada archivo

| Archivo | Para qué sirve |
|---|---|
| `empresas.xlsx` | **Lista de empresas** con su área y su clasificación. |
| `scraper/config.py` | Portales que se leen directamente y cómo; proceso de selección de cada firma. |
| `scraper/companies.py` | Lee el Excel y reconoce los nombres de empresa ("PwC España" → PwC). |
| `data/manual.json` | Ofertas añadidas a mano. |
| `docs/portales.json` | Portales descubiertos solos (lo escribe el robot). |
| `scraper/classify.py` | Reglas que deciden si algo es una práctica y su área, tipo y ciudad. Si una oferta sale mal clasificada, se arregla aquí. |
| `scraper/sources/` | Un lector por tipo de portal: `workday.py`, `oracle.py`, `successfactors.py` (KPMG, EY), `bnp.py`, `publicos.py` (Greenhouse, Lever…) y `adzuna.py`. |
| `scraper/main.py` | Junta todo: lee, filtra, conserva lo anterior si algo falla y genera la web. |
| `site/template.html` | El diseño de la web. |
| `docs/` | Lo que se publica: `index.html` (la web) y `data.json` (los datos). Lo actualiza el programa. |
| `tests/test_offline.py` | Pruebas sin internet: `python -m tests.test_offline` |
| `.github/workflows/actualizar.yml` | La tarea que GitHub ejecuta cada hora. |

## Probarlo en tu ordenador (opcional)

```bash
pip install -r requirements.txt
python -m tests.test_offline     # pruebas sin internet
python -m scraper.main           # revisión real (necesita internet)
```
Después abre `docs/index.html` en el navegador.

## Límites que conviene conocer

- Muchas firmas grandes tienen portales propios que el robot aún no lee (McKinsey, BCG, Deloitte, PwC, Accenture, Rothschild, Morgan Stanley…). Para ellas cuentan Adzuna y las ofertas añadidas a mano; se irán añadiendo lectores.
- Una firma que aparece en «sin prácticas abiertas» puede tenerlas en un portal que el robot todavía no lee: compruébalo en su web.
- GitHub puede retrasar unos minutos las tareas programadas cuando hay mucha carga.
- En repositorios públicos, GitHub pausa las tareas programadas si el repositorio pasa 60 días sin actividad. Los commits automáticos con datos nuevos suelen contar como actividad; si ves que se ha pausado, pulsa **Enable workflow** en la pestaña Actions.
- El programa se identifica, hace una pausa entre peticiones, solo lee páginas públicas (sin login) y guarda título, ciudad, fechas y enlace, no las descripciones completas.
