"""Block new source IDs with matching occurrence evidence; never merge victims."""
import hashlib
import json
import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ('id_evento', 'data', 'hora', 'cidade', 'latitude', 'longitude',
          'tipo_evento', 'nome_vitima', 'sexo', 'idade', 'agencia', 'arma', 'tipo')


def text(value):
    return ' '.join(unicodedata.normalize('NFC', str(value or '')).upper().split())


def coordinate(value, limit):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or number == 0 or abs(number) > limit:
            return None
        return str(number.quantize(Decimal('0.0000000001')))
    except (InvalidOperation, ValueError, TypeError):
        return None


def evidence(row):
    try:
        day = date.fromisoformat(str(row.get('data'))[:10]).isoformat()
        hour = row.get('hora')
        if isinstance(hour, timedelta):
            seconds = int(hour.total_seconds())
            if hour.total_seconds() != seconds or not 0 <= seconds < 86400:
                return None
            hour = f'{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}'
        else:
            match = re.fullmatch(r'(\d{1,2}):(\d{2}):(\d{2})(?:\.0+)?', str(hour))
            if not match:
                return None
            h, m, s = map(int, match.groups())
            if h > 23 or m > 59 or s > 59:
                return None
            hour = f'{h:02d}:{m:02d}:{s:02d}'
    except (ValueError, TypeError):
        return None
    lat = coordinate(row.get('latitude'), 90)
    lon = coordinate(row.get('longitude'), 180)
    city, nature = text(row.get('cidade')), text(row.get('tipo_evento'))
    if not lat or not lon or not city or not nature:
        return None
    return (day, hour, city, lat, lon, nature)


def identity(row):
    return tuple(text(row.get(k)) for k in ('nome_vitima', 'sexo', 'idade', 'agencia', 'arma'))


def known_victim(row):
    name = text(row.get('nome_vitima'))
    return bool(name) and not any(term in name for term in
        ('DESCONHECID', 'NAO IDENTIFIC', 'NÃO IDENTIFIC', 'SEM IDENTIFIC', 'IGNORAD')) and '\ufffd' not in name


class DuplicateGuard:
    def __init__(self, rows, report_path):
        self.rows = {}
        self.keys = {}
        self.report_path = Path(report_path)
        for row in rows:
            self.record(row)

    def record(self, row):
        eid = int(row['id_evento'])
        old = self.rows.get(eid)
        if old:
            oldkey = evidence(old)
            if oldkey is not None:
                self.keys[oldkey].discard(eid)
        self.rows[eid] = dict(row)
        key = evidence(row)
        if key is not None:
            self.keys.setdefault(key, set()).add(eid)

    def check(self, row):
        eid = int(row['id_evento'])
        key = evidence(row)
        if key is None:
            return
        # Existing source IDs are updates, not new insertions.
        if eid in self.rows:
            return
        candidates = self.keys.get(key, set()) - {eid}
        matches = sorted(other for other in candidates if identity(self.rows[other]) == identity(row))
        if not matches:
            return
        # Anonymous CVLI victims at the same scene cannot be deduplicated safely.
        anonymous_cvli = any(text(r.get('tipo')) == 'CVLI' for r in [row] + [self.rows[k] for k in matches]) and (
            not known_victim(row) or any(not known_victim(self.rows[k]) for k in matches))
        record = {'incoming_id_evento':eid, 'matching_id_eventos':matches,
                  'evidence_fields':['data','hora','cidade','latitude','longitude','tipo_evento',
                                     'nome_vitima','sexo','idade','agencia','arma'],
                  'fingerprint':hashlib.sha256(json.dumps(key + identity(row),ensure_ascii=False).encode('utf-8')).hexdigest(),
                  'action':'preserved_anonymous_cvli' if anonymous_cvli else 'blocked_for_review'}
        with self.report_path.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record,ensure_ascii=False) + '\n')
        if not anonymous_cvli:
            raise RuntimeError(f'Possivel duplicidade: novo id_evento {eid} coincide com {matches}. '
                               f'Nenhuma insercao desse registro realizada. Revise {self.report_path}.')
