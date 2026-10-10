import unittest
from datetime import date
from unittest.mock import patch
from processar_dados_status_mysql import discover_crimes
from source_coverage import check_cvli_cvp_coverage

class CatalogMock:
    def catalog(self,path):
        if path=="/environment":return [
            {"id":1,"name":"Fortaleza"},
            {"id":15,"name":"Capital Leste"},
            {"id":14,"name":"Capital Oeste"}]
        raise AssertionError(path)
    def call(self,verb,path,params=None):
        if path=="/scenario":
            env=params["environment"]
            return {"content":{
                1:[{"id":4807,"name":"FORTALEZA - CVLI"},
                   {"id":4809,"name":"FORTALEZA - CVP"}],
                15:[{"id":4512026,"name":"Capital Leste - CVP"}],
                14:[{"id":4512076,"name":"Capital Oeste - CVP"}]
            }[env],"last":True}
        if path.startswith("/scenario/"):
            sid=int(path.split("/")[-1])
            return {"eventTypes":{
                4807:[3877,3799,3800,3878],4809:[3842,3798],
                4512026:[3842,3798,4424376,4424377],
                4512076:[3842,3798,4424376,4424377]
            }[sid],"sources":[204]}
        raise AssertionError(path)

class VolumeMock:
    def call(self,verb,path,params=None,json=None):
        assert path=="/event/occurrences"
        tid=json["eventTypesId"]
        return {"totalElements":{3877:30,3842:300,4424376:45}.get(tid,0)}

TYPES=[
    {"id":3877,"name":"HOMICIDIO DOLOSO"},
    {"id":3799,"name":"ROUBO SEGUIDO DE MORTE"},
    {"id":3800,"name":"LESAO CORPORAL SEGUIDA DE MORTE"},
    {"id":3878,"name":"FEMINICIDIO"},
    {"id":3842,"name":"ROUBO A PESSOA"},
    {"id":3798,"name":"ROUBO TENTATIVA"},
    {"id":4424376,"name":"ROUBO DE VEICULO CARRO"},
    {"id":4424377,"name":"ROUBO TENTATIVA"}
]
class CvpUnionTests(unittest.TestCase):
    def test_regions_extend_fortaleza_cvp_without_duplicates(self):
        ids,cvli,cvp,definitions=discover_crimes(CatalogMock(),TYPES)
        self.assertEqual(cvli,{3877,3799,3800,3878})
        self.assertEqual(cvp,{3842,3798,4424376,4424377})
        self.assertEqual(len(ids),8)
        self.assertEqual(len([d for d in definitions if "Capital" in d["name"]]),2)
    def test_healthy_cvli_cvp_source_is_not_blocked_by_shots(self):
        status=check_cvli_cvp_coverage(VolumeMock(),64,TYPES,{3877},{3842,4424376},date(2026,10,9))
        self.assertEqual(status["status"],"ok_cvli_cvp")
        self.assertEqual(status["total_cvli_controle"],90)
        self.assertEqual(status["total_cvp_controle"],1035)
    def test_only_cvli_cvp_validation_never_opens_database(self):
        import processar_dados_status_mysql as mod
        class Client:
            def __init__(self,*args,**kwargs):pass
            def catalog(self,path):
                return ([{"id":64,"name":"Fortaleza"}]+[{"id":i,"name":f"Municipio {i}"} for i in range(1,184) if i!=64]+[{"id":184,"name":"Municipio 184"}]) if path=="/city" else TYPES
        healthy={"status":"ok_cvli_cvp","inicio":"2026-07-01","fim":"2026-09-30",
                 "total_cvli_controle":90,"total_cvp_controle":1035}
        with patch.object(mod,"authenticate",return_value={}),patch.object(mod,"Client",Client),\
             patch.object(mod,"discover_crimes",return_value=(list(range(8)),{3877},{3842,4424376},[{"name":"FORTALEZA - CVLI"},{"name":"Capital Leste - CVP"}])),\
             patch.object(mod,"check_cvli_cvp_coverage",return_value=healthy),\
             patch.object(mod,"save_json") as save,patch.object(mod,"prepare_db") as db,\
             patch("sys.argv",["program","--inicio","2026-07-01","--fim","2026-10-09","--somente-cvli-cvp","--validar-fonte"]):
            # IDs must agree with mock catalog's eight actual IDs.
            with patch.object(mod,"discover_crimes",return_value=(sorted(int(t["id"]) for t in TYPES),{3877},{3842,4424376},[{"name":"FORTALEZA - CVLI"},{"name":"Capital Leste - CVP"}])):
                mod.main()
            db.assert_not_called()
            save.assert_called_once()
if __name__=="__main__":unittest.main(verbosity=2)
