import json
import tempfile
import unittest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from duplicate_guard import DuplicateGuard
from processar_dados_status_mysql import save_event


class DuplicateGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.report = Path(self.temp.name) / 'report.jsonl'
        self.row = dict(id_evento=1, data=date(2026, 1, 1), hora=timedelta(hours=1),
                        cidade='Fortaleza', latitude=Decimal('-3.1234567890'),
                        longitude=Decimal('-38.1234567890'), tipo_evento='ROUBO DE VEICULO MOTO',
                        nome_vitima='Pessoa Teste', sexo='M', idade='30', agencia='SSPDS',
                        arma='Arma de fogo', tipo='cvp')
        self.guard = DuplicateGuard([self.row], self.report)

    def test_different_source_same_evidence_blocked(self):
        with self.assertRaises(RuntimeError):
            self.guard.check({**self.row, 'id_evento':2, 'data':'2026-01-01', 'hora':'1:00:00',
                              'latitude':-3.123456789, 'longitude':'-38.123456789'})
        report = json.loads(self.report.read_text())
        self.assertEqual(report['matching_id_eventos'], [1])

    def test_existing_id_can_be_reprocessed(self):
        self.guard.check(self.row)
        self.guard.check({**self.row, 'tipo':'crime'})

    def test_distinct_victim_or_evidence_preserved(self):
        changes = dict(nome_vitima='Outra Pessoa', hora='02:00:00', data='2026-01-02',
                       longitude='-38.1234567891', cidade='Sobral', tipo_evento='FURTO',
                       idade='31', agencia='OUTRA', arma='Outra', sexo='F')
        for field, value in changes.items():
            with self.subTest(field=field):
                self.guard.check({**self.row, 'id_evento':2, field:value})

    def test_unknown_cvli_victims_preserved_and_reported(self):
        for name in (None, 'DESCONHECIDO DO SEXO MASCULINO', 'Jos\ufffd'):
            row = {**self.row, 'nome_vitima':name, 'tipo':'cvli'}
            guard = DuplicateGuard([row], self.report)
            guard.check({**row, 'id_evento':2})
        self.assertTrue(all(json.loads(r)['action']=='preserved_anonymous_cvli'
                            for r in self.report.read_text().splitlines()))

    def test_known_cvli_same_victim_blocked(self):
        row = {**self.row, 'tipo':'cvli'}
        with self.assertRaises(RuntimeError):
            DuplicateGuard([row], self.report).check({**row, 'id_evento':2})

    def test_missing_or_invalid_fields_do_not_prove_duplicate(self):
        for field, value in [('hora',None),('hora','25:00:00'),('latitude',0),
                             ('longitude',None),('data','invalid')]:
            row = {**self.row, field:value}
            DuplicateGuard([row],self.report).check({**row,'id_evento':2})

    def test_index_tracks_current_batch_and_updates(self):
        guard = DuplicateGuard([], self.report)
        guard.record(self.row)
        with self.assertRaises(RuntimeError):
            guard.check({**self.row,'id_evento':2})
        guard.record({**self.row, 'data':'2026-01-02'})
        guard.check({**self.row,'id_evento':2})

    def test_save_event_checks_before_sql(self):
        class Cursor:
            def __init__(self): self.calls=[]
            def execute(self,*args): self.calls.append(args)
        fields=['id_evento','nome_vitima','sexo','idade','tipo_evento','agencia','cidade',
                'arma','data','hora','latitude','longitude','ais','bairro','consolidado','tipo']
        columns={k:'varchar(255)' for k in fields}
        columns.update(_has_unique=True, _duplicate_guard=self.guard)
        event=dict(id=2,eventType=999,eventTypeName=self.row['tipo_evento'],
                   victimName='Pessoa Teste',victimSex='M',victimAge='30',agencyName='SSPDS',
                   city=64,cityName='Fortaleza',crimeWeapon='Arma de fogo',crimeDate='2026-01-01',crimeHour='01:00:00',
                   latitude='-3.123456789',longitude='-38.123456789')
        cur=Cursor()
        with self.assertRaises(RuntimeError): save_event(cur,event,columns,set(),set(),{64:'Fortaleza'})
        self.assertEqual(cur.calls, [])
        event['victimName']='Outra Pessoa'
        save_event(cur,event,columns,set(),set(),{64:'Fortaleza'})
        self.assertEqual(len(cur.calls),2)
        self.assertIn(2,self.guard.rows)


if __name__=='__main__': unittest.main()
