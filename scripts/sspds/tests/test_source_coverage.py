import calendar
import unittest
from unittest.mock import patch
from datetime import date
from source_coverage import check_status_coverage,last_full_months

class FakeClient:
    def __init__(self,cvli=5,shots=0,algorithm=0):
        self.cvli=cvli;self.shots=shots;self.algorithm=algorithm
        self.requests=[]
    def call(self,method,path,params=None,json=None):
        self.requests.append((path,json))
        if path=="/algorithms/load_events":
            return [{}]*self.algorithm
        if path=="/event/occurrences":
            tid=json["eventTypesId"]
            return {"totalElements":self.cvli if tid==3802 else self.shots}
        raise AssertionError(path)
TYPES=[
    {"id":3896,"name":"DISPARO DE ARMA"},
    {"id":3894,"name":"DISPARO DE ARMA SEM DANO"},
    {"id":4221774,"name":"FORTALEZA - DISPARO DE ARMA"},
    {"id":3802,"name":"HOMICIDIO DOLOSO"}
]
SCENARIOS=[{"id":4221775,"name":"FORTALEZA - DISPARO DE ARMA"}]

class SourceCoverageTests(unittest.TestCase):
    def test_previous_full_months_on_partial_month(self):
        x=last_full_months(date(2026,10,9))
        self.assertEqual(x[0],(date(2026,7,1),date(2026,7,31)))
        self.assertEqual(x[-1],(date(2026,9,1),date(2026,9,30)))
    def test_year_change(self):
        x=last_full_months(date(2026,2,10))
        self.assertEqual(x[0][0],date(2025,11,1))
        self.assertEqual(x[-1][1],date(2026,1,31))
    def test_future_requested_end_does_not_mark_current_month_complete(self):
        x=last_full_months(date(2026,10,31),as_of=date(2026,10,9))
        self.assertEqual(x[-1][1],date(2026,9,30))
    def test_missing_shots_blocks_zero_marking(self):
        c=FakeClient(cvli=7,shots=0,algorithm=0)
        result=check_status_coverage(c,64,TYPES,{3802},SCENARIOS,date(2026,10,9))
        self.assertEqual(result["status"],"lacuna_disparos")
        self.assertEqual(result["total_disparos_paginado"],0)
        self.assertEqual(result["total_cvli_controle"],21)
        self.assertIn("4221774",result["tipos_disparo"])
    def test_disagreement_is_detected(self):
        c=FakeClient(cvli=7,shots=0,algorithm=2)
        self.assertEqual(check_status_coverage(c,64,TYPES,{3802},SCENARIOS,date(2026,10,9))["status"],"divergencia_de_endpoints")
    def test_control_does_not_work(self):
        c=FakeClient(cvli=0,shots=0,algorithm=0)
        self.assertEqual(check_status_coverage(c,64,TYPES,{3802},SCENARIOS,date(2026,10,9))["status"],"inconclusivo_sem_controle")
    def test_covered_is_not_falsely_missing(self):
        c=FakeClient(cvli=7,shots=1,algorithm=1)
        self.assertEqual(check_status_coverage(c,64,TYPES,{3802},SCENARIOS,date(2026,10,9))["status"],"cobertura_a_investigar")
    def test_legacy_period_not_blocked_automatically(self):
        c=FakeClient()
        self.assertEqual(check_status_coverage(c,64,TYPES,{3802},SCENARIOS,date(2022,1,31))["status"],"historico_nao_validado")
        self.assertEqual(c.requests,[])
    def test_direct_disparo_type_added_even_if_scenario_excludes_it(self):
        from processar_dados_status_mysql import discover_crimes
        class MetadataClient:
            def catalog(self,path):
                return {"/environment":[{"id":1,"name":"Fortaleza"}]}[path]
            def call(self,method,path,params=None):
                if path=="/scenario":
                    return {"content":[{"id":4221775,"name":"FORTALEZA - DISPARO DE ARMA"}],"last":True}
                if path=="/scenario/4221775":
                    return {"eventTypes":[3896,3894],"sources":[203]}
                raise AssertionError(path)
        selected,_,_,_=discover_crimes(MetadataClient(),TYPES)
        self.assertIn(4221774,selected)
        self.assertIn(3896,selected)
    def test_normal_import_is_blocked_before_database(self):
        import processar_dados_status_mysql as mod
        class CatalogClient:
            def __init__(self,*args,**kwargs):pass
            def catalog(self,path):
                return ([{"id":64,"name":"Fortaleza"}]+[{"id":i,"name":f"Municipio {i}"} for i in range(1,184) if i!=64]+[{"id":184,"name":"Municipio 184"}]) if path=="/city" else TYPES
        incomplete={"status":"lacuna_disparos","total_disparos_paginado":0,"total_cvli_controle":70}
        with patch.object(mod,"authenticate",return_value={}),patch.object(mod,"Client",CatalogClient),patch.object(mod,"discover_crimes",return_value=([3896,3802],{3802},set(),SCENARIOS)),patch.object(mod,"check_status_coverage",return_value=incomplete),patch.object(mod,"save_json") as save,patch.object(mod,"prepare_db") as database,patch("sys.argv",["program","--inicio","2026-07-01","--fim","2026-09-30","--todos-cenarios","--confirmar-gravacao"]):
            with self.assertRaisesRegex(RuntimeError,"Coleta bloqueada"):
                mod.main()
            database.assert_not_called()
            self.assertEqual(save.call_count,1)
if __name__=="__main__":unittest.main(verbosity=2)
