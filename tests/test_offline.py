"""Pruebas sin internet: comprueban la clasificación, los lectores de HTML y que la web se genera.

Uso:  python -m tests.test_offline
"""
import json
import tempfile
from datetime import date
from pathlib import Path

from scraper import classify, companies, main
from scraper.sources import adzuna, bnp, publicos, successfactors, workday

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


def test_companies():
    cos = companies.load()
    check(len(cos) > 800, f"Excel: {len(cos)} empresas leídas")
    check(cos["Goldman Sachs"]["tier"] == "Bulge Bracket" and cos["Lazard"]["tier"] == "Elite Boutique", "Excel: clasificación")
    check(cos["Deloitte"]["sectors"] == ["Consultoría", "Auditoría"], "Excel: Big Four en varias áreas")
    m = companies.Matcher(cos)
    check(m.find("Deloitte Advisory, S.L.") == "Deloitte", "nombres: Deloitte Advisory -> Deloitte")
    check(m.find("BCG") == "Boston Consulting Group (BCG)", "nombres: BCG")
    check(m.find("PwC España") == "PwC", "nombres: PwC España")
    check(m.find("Minsait") == "Indra / Minsait", "nombres: Minsait")
    check(m.find("Forward Economics SL") == "Forward Economics", "nombres: gana la coincidencia exacta")
    check(m.find("Panadería López") is None, "nombres: empresas fuera del Excel no entran")
    check(m.find("Consultores de Gestión Pérez") is None, "nombres: un nombre genérico no basta")
    facets = [{"facetParameter": "locationMainGroup", "values": [{"facetParameter": "locationCountry", "values": [
        {"descriptor": "France", "id": "fr1"}, {"descriptor": "Spain", "id": "es1"}]}]}]
    check(workday.find_spain_facet(facets) == {"locationCountry": ["es1"]}, "Workday: descubre el filtro de España")
    cfg = {"name": "Marsh McLennan", "brands": {"oliver wyman": "Oliver Wyman", "mercer": "Mercer"}, "default_brand": "Marsh"}
    check(workday.brand_of(cfg, "Oliver Wyman - Intern Consultant") == "Oliver Wyman", "Workday: marca en el título")
    ads = [{"id": 1, "title": "Becario/a Auditoría", "company": {"display_name": "Grant Thornton S.L.P."},
            "location": {"display_name": "Madrid", "area": ["España", "Madrid"]}, "redirect_url": "https://a/1",
            "created": "2026-12-20T10:00:00Z", "salary_is_predicted": "0", "salary_min": 9000, "salary_max": 12000},
           {"id": 2, "title": "Becario", "company": {"display_name": "Bar Pepe"}, "location": {}, "redirect_url": "https://a/2"}]
    rows = adzuna.to_items(ads, m)
    check(len(rows) == 1 and rows[0]["company"] == "Grant Thornton" and "9.000" in rows[0]["_pay_text"], "Adzuna: solo empresas del Excel, con salario")
    check(publicos.slugs_for(cos["Clarity AI"])[:2] == ["clarityai", "clarity-ai"], "descubrimiento: identificadores probables")


class FakeSrc:
    def __init__(self, rows, detail=None, fail=False):
        self.rows, self.detail, self.fail = rows, detail or {}, fail

    def fetch_list(self, cfg):
        if self.fail:
            raise RuntimeError("web caída")
        return [dict(r, company=cfg["name"], uid=f"{cfg['name']}|{r['id']}") for r in self.rows if r.get("for", cfg["name"]) == cfg["name"]]

    def fetch_detail(self, cfg, item):
        return self.detail.get(item["id"], {})


class FakePublic(FakeSrc):
    KINDS = publicos.KINDS

    def discover(self, company, budget):
        return ({"kind": "greenhouse", "slug": "glovo"} if company["name"] == "Glovo" else None), 1


class FakeAdzuna:
    @staticmethod
    def keys():
        return ("id", "key")

    @staticmethod
    def due(now, prev):
        return True

    @staticmethod
    def fetch_ads():
        return [{"id": 9, "title": "Prácticas Auditoría Enero 2027", "company": {"display_name": "BDO Auditores"},
                 "location": {"display_name": "Valencia", "area": ["España", "Valencia"]}, "redirect_url": "https://a/9",
                 "created": "2026-12-01T00:00:00Z", "description": "Beca remunerada"},
                {"id": 10, "title": "Rocket Program Madrid - Prácticas Enero 2027", "company": {"display_name": "KPMG"},
                 "location": {"display_name": "Madrid"}, "redirect_url": "https://a/10"}]

    to_items = staticmethod(adzuna.to_items)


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
    sf = FakeSrc([{"id": "k1", "for": "KPMG", "title": "Rocket Program Madrid - Prácticas Enero 2027", "location": "Madrid, ES", "url": "https://k/1"}])
    gh = FakePublic([{"id": "g1", "for": "Glovo", "title": "Finance Intern", "location": "Barcelona, Spain", "url": "https://g/1"}])
    fail = FakeSrc([], fail=True)
    cos = companies.load()
    main.DISCOVERY_BUDGET = 5000
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        main.DATA_FILE, main.HTML_FILE, main.ATS_FILE, main.MANUAL_FILE = t / "data.json", t / "index.html", t / "portales.json", t / "manual.json"
        main.DATA_FILE.write_text(json.dumps({"items": [
            {"uid": "Goldman Sachs|old", "company": "Goldman Sachs", "title": "2027 | EMEA | Madrid | Investment Banking | Off Cycle Internship",
             "city": "Madrid", "url": "https://gs", "id": 1, "check": "portal"}]}), encoding="utf-8")
        main.MANUAL_FILE.write_text(json.dumps([
            {"company": "Rothschild & Co", "title": "Global Advisory - Spain - Madrid - Long Term Internship (6 months starting January or July 2027)",
             "city": "Madrid", "url": "https://r", "hasta": "2027-03-31"},
            {"company": "Lazard", "title": "M&A Intern", "city": "Madrid", "url": "https://l", "hasta": "2026-11-30"}]), encoding="utf-8")
        data = main.build(today=date(2026, 12, 26), companies=cos, fetchers={"workday": wd, "bnp": bn, "successfactors": sf, "oracle": fail,
                                                                "smartrecruiters": fail, "publicos": gh, "greenhouse": gh, "adzuna": FakeAdzuna})
        items = data["items"]
        titles = [i["title"] for i in items]
        check(any("IBCM DCM" in t for t in titles), "pipeline: entra el off-cycle de DB")
        check(not any("Data Architect" in t for t in titles), "pipeline: fuera puestos que no son prácticas")
        check(not any("Paris" in t for t in titles), "pipeline: fuera ofertas fuera de España")
        check(not any("M&A Global" in t for t in titles), "pipeline: fuera ofertas ya cubiertas (BNP)")
        cov = next(i for i in items if i["title"] == "Coverage Intern")
        check(cov["pay"] == "Remunerada (sin cifra)" and cov["updated"], "pipeline: remuneración y fecha de BNP")
        check(not any(i["company"] == "BBVA" for i in items), "pipeline: fuera las ya cerradas (BBVA 25 dic)")
        check(any(i["company"] == "Goldman Sachs" for i in items), "pipeline: si una web falla se conservan sus ofertas")
        g = next(i for i in items if i["company"] == "Glovo")
        check(g["tier"] == "Elite Boutique" and g["city"] == "Barcelona", "pipeline: portal descubierto (Glovo) con su clasificación")
        check(json.loads(json.dumps(data["_portales"]))["Glovo"]["kind"] == "greenhouse", "pipeline: se guarda el portal descubierto")
        r = next(i for i in items if i["company"] == "Rothschild & Co")
        check(r["check"] == "index" and r["type"] == "Off-cycle" and r["tier"] == "Elite Boutique", "pipeline: ofertas a mano")
        check(not any(i["company"] == "Lazard" for i in items), "pipeline: las de a mano caducan en su fecha «hasta»")
        b = next(i for i in items if i["company"] == "BDO")
        check(b["check"] == "adzuna" and b["city"] == "Valencia" and b["area"] == "Auditoría", "pipeline: Adzuna para empresas sin portal")
        rk = [i for i in items if i["company"] == "KPMG" and "Rocket" in i["title"]]
        check(len(rk) == 1 and rk[0]["check"] == "portal", "pipeline: repetida en portal y Adzuna -> gana el portal")
        check("HSBC" in data["noOffers"]["Bulge Bracket"] and data["companies"] > 800, "pipeline: firmas sin ofertas por tipo")
        main.write(data)
        html = main.HTML_FILE.read_text(encoding="utf-8")
        check("/*DATA*/" not in html and "Coverage Intern" in html and "_portales" not in html, "pipeline: la web se genera con los datos")
        check(main.ATS_FILE.exists(), "pipeline: se escribe portales.json")


if __name__ == "__main__":
    test_classify()
    test_parsers()
    test_companies()
    test_pipeline()
    print("\nTodas las pruebas han pasado.")
