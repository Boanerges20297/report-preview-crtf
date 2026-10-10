"""Contratos de armazenamento Ceara: cidade do evento, consulta sem cityId e validacao somente leitura."""
import unittest
from datetime import date
from unittest.mock import patch
from processar_dados_status_mysql import build_occurrence_body,save_event

class RowGuard:
    def __init__(self):self.rows={}
    def check(self,row):pass
    def record(self,row):self.rows[row["id_evento"]]=row

class Cursor:
    def __init__(self):self.calls=[]
    def execute(self,*args):self.calls.append(args)

FIELDS=["id_evento","nome_vitima","sexo","idade","tipo_evento","bairro","agencia",
        "cidade","arma","data","hora","latitude","longitude","ais","consolidado","tipo"]

def sample_event(cityid,cityName):
    return {"id":8888888,"city":cityid,"cityName":cityName,
            "eventType":3877,"eventTypeName":"HOMICIDIO DOLOSO",
            "crimeDate":"2026-09-01","crimeHour":"13:00:00",
            "latitude":"-3.7","longitude":"-38.5",
            "victimName":"Pessoa Teste","victimSex":"M","victimAge":"20"}

class StateStorageTests(unittest.TestCase):
    def test_default_query_has_no_municipal_filter(self):
        body=build_occurrence_body(date(2026,9,1),date(2026,9,30),3877)
        self.assertNotIn("cityId",body)
        self.assertEqual(body["eventTypesId"],3877)
    def test_optional_fortaleza_filter(self):
        body=build_occurrence_body(date(2026,9,1),date(2026,9,30),3877,64)
        self.assertEqual(body["cityId"],64)
    def test_city_name_is_resolved_from_detail_id_not_hardcoded(self):
        for id_,name in ((64,"Fortaleza"),(118,"Sobral"),(103,"Pacajus"),(112,"Russas")):
            with self.subTest(city=name):
                cur=Cursor();guard=RowGuard()
                cols={k:"varchar(255)" for k in FIELDS}
                cols["id_evento"]="bigint"
                cols.update(_has_unique=True,_duplicate_guard=guard)
                save_event(cur,sample_event(id_,name),cols,{3877},set(),
                           {64:"Fortaleza",118:"Sobral",103:"Pacajus",112:"Russas"})
                self.assertEqual(guard.rows[8888888]["cidade"],name)
                self.assertEqual(guard.rows[8888888]["tipo"],"cvli")
                self.assertEqual(len(cur.calls),2)
    def test_importer_normalizes_current_sspds_ais_id_before_sql(self):
        cur=Cursor();guard=RowGuard()
        cols={k:"varchar(255)" for k in FIELDS}
        cols["ais"]="int"
        cols["id_evento"]="bigint"
        cols.update(_has_unique=True,_duplicate_guard=guard)
        ev=sample_event(64,"Fortaleza")
        ev.update(ais=4464272,aisName="AIS 18")
        save_event(cur,ev,cols,{3877},set(),{64:"Fortaleza"})
        self.assertEqual(guard.rows[8888888]["ais"],18)
        self.assertEqual(len(cur.calls),2)
    def test_importer_rejects_ais_mismatch_before_sql(self):
        cur=Cursor();guard=RowGuard()
        cols={k:"varchar(255)" for k in FIELDS}
        cols["id_evento"]="bigint"
        cols.update(_has_unique=True,_duplicate_guard=guard)
        ev=sample_event(64,"Fortaleza")
        ev.update(ais=4464272,aisName="AIS 19")
        with self.assertRaisesRegex(RuntimeError,"Divergencia"):
            save_event(cur,ev,cols,{3877},set(),{64:"Fortaleza"})
        self.assertEqual(cur.calls,[])
    def test_unknown_municipality_blocked_before_sql(self):
        cur=Cursor();cols={k:"varchar(255)" for k in FIELDS}
        cols.update(_has_unique=True,_duplicate_guard=RowGuard())
        with self.assertRaisesRegex(RuntimeError,"municipio 199"):
            save_event(cur,sample_event(199,"Outro"),cols,{3877},set(),{64:"Fortaleza"})
        self.assertEqual(cur.calls,[])
    def test_municipality_mismatch_blocked_before_sql(self):
        cur=Cursor();cols={k:"varchar(255)" for k in FIELDS}
        cols.update(_has_unique=True,_duplicate_guard=RowGuard())
        with self.assertRaisesRegex(RuntimeError,"diverge"):
            save_event(cur,sample_event(118,"Fortaleza"),cols,{3877},set(),
                       {64:"Fortaleza",118:"Sobral"})
        self.assertEqual(cur.calls,[])
    def test_statewide_coverage_query_omits_cityId(self):
        from source_coverage import check_cvli_cvp_coverage
        class Api:
            def __init__(self):self.calls=[]
            def call(self,method,path,params=None,json=None):
                self.calls.append(json)
                return {"totalElements":10}
        api=Api()
        names=[
            {"id":3877,"name":"HOMICIDIO DOLOSO"},
            {"id":3842,"name":"ROUBO A PESSOA"},
            {"id":4424376,"name":"ROUBO DE VEICULO CARRO"}
        ]
        answer=check_cvli_cvp_coverage(api,None,names,{3877},{3842,4424376},date(2026,10,9))
        self.assertEqual(answer["status"],"ok_cvli_cvp")
        self.assertTrue(api.calls)
        self.assertTrue(all("cityId" not in body for body in api.calls))
if __name__=="__main__":
    unittest.main(verbosity=2)
