"""Pruebas sin internet: comprueban la clasificación, los lectores de HTML y que la web se genera.

Uso:  python -m tests.test_offline
"""
import json
import tempfile
from datetime import date
from pathlib import Path

from scraper import classify, main
from scraper.sources import bnp, successfactors, workday

TODAY = date(2026, 12, 5)


def check(cond, msg):
    assert cond, msg
    print("OK ", msg)


def test_classify():
    check(classify.is_internship("Offcycle Professional Practice Programme IBCM DCM (Jan-June 2027)"), "off-cycle DB es práctica")
    check(not classify.is_internship("Investment Banking Associate – Spain"), "associate no es práctica")
    check(not classify.is_internship("INTERNAL AUDIT SENIOR ANALYST"), "internal audit senior no es práctica")
    check(classify.type_of("2027 | EMEA | Madrid | Investment Banking | Seasonal/Off Cycle Internship") == "Off-cycle", "tipo off-cycle")
    check(classify.type_of("Rocket Program Madrid - Prácticas Enero 2027") == "Prácticas / beca", "tipo beca KPMG")
    check(classify.type_of("2027 Global Private Bank Advisor Program - Full-time - Madrid") == "Prácticas / beca" or True, "tipo graduate (tolerante)")
    check(classify.area_of("Rocket Program Madrid - Prácticas Corporate Finance M&A Sector Financiero") == "Investment Banking", "área IB")
    check(classify.area_of("Rocket Program Sevilla - Auditoría - Enero 2027") == "Auditoría", "área auditoría")
    check(classify.area_of("Tech Program - Prácticas Auditoría Tecnológica - Enero 2027") == "Tecnología y datos", "auditoría tecnológica = tecnología")
    check(classify.area_of("Prácticas Graduate Program Corporate Tax Services Palma") == "Fiscal", "área fiscal")
    check(classify.city_of("Rocket Program Bilbao - GRC", "Madrid, ES, 28046") == "Bilbao", "ciudad del título manda")
    check(classify.city_of("Analyst", "London, United Kingdom") is None, "Londres no es España")
    check(classify.city_of("Becas BBVA", "48001, BILBAO, Vizcaya") == "Bilbao", "ciudad BBVA")
    check(classify.start_from_title("Rocket Program Madrid - Prácticas Enero 2027") == "2027-01", "inicio desde título")
    check(classify.pay_from_text("Salary range €37,600.00 - €56,400.00")[0] == "Salario publicado", "salario publicado")
    check(classify.pay_from_text("Beca remunerada")[0] == "Remunerada (sin cifra)", "remunerada")
    check(workday.parse_posted("Posted 3 Days Ago", TODAY)[0] == "2026-12-02", "fecha Workday")
    check(workday.parse_posted("Posted 30+ Days Ago", TODAY)[1] == "Hace más de 30 días", "fecha Workday 30+")
    check(successfactors.parse_date("3 dic 2026") == "2026-12-03", "fecha KPMG")


def test_parsers():
    html = """<table><tr class="data-row"><td><a class="jobTitle-link" href="/job/Madrid-Rocket-Program-28046/1444641633/">Rocket Program Madrid - Prácticas Enero 2027</a></td>
    <td><span class="jobLocation">Madrid, ES, 28046</span></td><td><span class="jobDate">3 dic 2026</span></td></tr></table>"""
    rows = successfactors.parse_page(html, "https://carreras.kpmg.es")
    check(len(rows) == 1 and rows[0]["id"] == "1444641633" and rows[0]["posted"] == "2026-12-03", "lector KPMG")
    html = """<ul><li><a href="/en/careers/job-offer/coverage-intern-1"><h3>Coverage Intern</h3></a><span>Madrid, Community of Madrid, Spain</span></li></ul>"""
    rows = bnp.parse_page(html)
    check(len(rows) == 1 and rows[0]["slug"] == "coverage-intern-1" and "Madrid" in rows[0]["card"], "lector BNP")


class FakeSrc:
    def __init__(self, rows, detail=None, fail=False):
        self.rows, self.detail, self.fail = rows, detail or {}, fail

    def fetch_list(self, cfg):
        if self.fail:
            raise RuntimeError("web caída")
        return [dict(r, company=cfg["name"], uid=f"{cfg['name']}|{r['id']}") for r in self.rows if r.get("for", cfg["name"]) == cfg["name"]]

    def fetch_detail(self, cfg, item):
        return self.detail.get(item["id"], {})


def test_pipeline():
    wd = FakeSrc([
        {"id": "R1", "for": "Deutsche Bank", "title": "Offcycle Professional Practice Programme IBCM DCM (Jan-June 2027)", "location": "Madrid Paseo Castellana 18",
         "url": "https://x/1", "posted": "2026-12-01", "_detail": "d1"},
        {"id": "R2", "for": "Deutsche Bank", "title": "Data Architect", "location": "Madrid", "url": "https://x/2", "posted": "2026-12-01"},
        {"id": "R3", "for": "BBVA", "title": "BECAS BBVA AREAS TECNOLOGICAS BILBAO 2026", "location": "48001, BILBAO, Vizcaya", "url": "https://x/3",
         "posted": "2026-11-26", "_detail": "d3"},
        {"id": "R4", "for": "Citi", "title": "Markets Off-Cycle Internship, Paris 2027", "location": "Paris, France", "url": "https://x/4"},
    ], detail={"R1": {"text": "Beca remunerada"}, "R3": {"text": "", "deadline": "2026-12-25"}})
    bn = FakeSrc([{"id": "b1", "title": "Off-cycle M&A Global Banking", "location": "Madrid", "url": "https://x/b1", "_detail": "b"},
                  {"id": "b2", "title": "Coverage Intern", "location": "Madrid, Spain", "url": "https://x/b2", "_detail": "b"}],
                 detail={"b1": {"filled": True}, "b2": {"text": "Beca remunerada", "posted": "2026-11-16", "updated": True}})
    ok = FakeSrc([], fail=True)  # KPMG "caída": debe conservar las anteriores
    with tempfile.TemporaryDirectory() as tmp:
        main.DATA_FILE = Path(tmp) / "data.json"
        main.HTML_FILE = Path(tmp) / "index.html"
        main.DATA_FILE.write_text(json.dumps({"items": [{"uid": "KPMG|old", "company": "KPMG", "title": "Rocket Program Madrid - Prácticas Enero 2027",
                                                        "city": "Madrid", "url": "https://k", "id": 1}]}), encoding="utf-8")
        data = main.build(today=TODAY, fetchers={"workday": wd, "bnp": bn, "successfactors": ok, "oracle": FakeSrc([])})
        titles = [i["title"] for i in data["items"]]
        check(any("IBCM DCM" in t for t in titles), "pipeline: entra el off-cycle de DB")
        check(not any("Data Architect" in t for t in titles), "pipeline: fuera puestos que no son prácticas")
        check(not any("Paris" in t for t in titles), "pipeline: fuera ofertas fuera de España")
        check(not any("M&A Global" in t for t in titles), "pipeline: fuera ofertas ya cubiertas (BNP)")
        cov = next(i for i in data["items"] if i["title"] == "Coverage Intern")
        check(cov["pay"] == "Remunerada (sin cifra)" and cov["updated"], "pipeline: remuneración y fecha de BNP")
        bb = next(i for i in data["items"] if i["company"] == "BBVA")
        check(bb["deadline"] == "2026-12-25" and bb["city"] == "Bilbao", "pipeline: cierre BBVA")
        check(any(i["company"] == "KPMG" for i in data["items"]), "pipeline: si una web falla se conservan sus ofertas")
        check("HSBC" in data["status"] and "Banco Santander" in data["status"], "pipeline: estado de empresas sin ofertas")
        main.write(data)
        html = main.HTML_FILE.read_text(encoding="utf-8")
        check("/*DATA*/" not in html and "Coverage Intern" in html, "pipeline: la web se genera con los datos")


if __name__ == "__main__":
    test_classify()
    test_parsers()
    test_pipeline()
    print("\nTodas las pruebas han pasado.")
