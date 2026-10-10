"""Garante que executar o coletor sem filtros municipals assume Ceara inteiro e CVLI/CVP."""
import unittest
from unittest.mock import patch
import processar_dados_status_mysql as mod

class StatewideDefaultTests(unittest.TestCase):
    def test_default_is_statewide_cvli_cvp_and_readonly_validation(self):
        catalog_cities=[{"id":64,"name":"Fortaleza"}]+[
            {"id":i,"name":f"Municipio {i}"} for i in range(1,184) if i!=64
        ]+[{"id":184,"name":"Municipio 184"}]
        names=[{"id":3877,"name":"HOMICIDIO DOLOSO"},
               {"id":3842,"name":"ROUBO A PESSOA"},
               {"id":4424376,"name":"ROUBO DE VEICULO CARRO"}]
        class Client:
            def __init__(self,*args,**kwargs):pass
            def catalog(self,path):
                return catalog_cities if path=="/city" else names
        selected=([3877,3842,4424376],{3877},{3842,4424376},
                  [{"name":"FORTALEZA - CVLI"},{"name":"Capital Leste - CVP"}])
        healthy={"status":"ok_cvli_cvp","inicio":"2026-07-01","fim":"2026-09-30",
                 "total_cvli_controle":50,"total_cvp_controle":100}
        with patch.object(mod,"authenticate",return_value={}),\
             patch.object(mod,"Client",Client),\
             patch.object(mod,"discover_crimes",return_value=selected),\
             patch.object(mod,"check_cvli_cvp_coverage",return_value=healthy) as coverage,\
             patch.object(mod,"check_status_coverage") as legacy,\
             patch.object(mod,"save_json"),\
             patch.object(mod,"prepare_db") as db,\
             patch("sys.argv",["collector","--inicio","2026-07-01","--fim","2026-10-09","--validar-fonte"]):
            mod.main()
            self.assertIsNone(coverage.call_args.args[1])  # cityId omitted = statewide
            legacy.assert_not_called()
            db.assert_not_called()
if __name__=="__main__":unittest.main()
