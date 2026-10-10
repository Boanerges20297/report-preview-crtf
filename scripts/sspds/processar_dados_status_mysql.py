import argparse, calendar, json, os, time
from datetime import date, timedelta
from pathlib import Path
import requests
from occurrence_classification import classify_event
from duplicate_guard import DuplicateGuard, FIELDS
from source_coverage import check_status_coverage, check_cvli_cvp_coverage
from neighborhoods import bairro_fortaleza

ORIGIN = 'https://spca.sspds.ce.gov.br'
BASE = ORIGIN + '/status'
OIDC_KEY = 'oidc.user:' + ORIGIN + '/keycloak/realms/SSPDS:cotic-status'

class Client:
    def __init__(self, user):
        self.user = user
        self.session = requests.Session()
    def refresh(self):
        token = self.user.get('refresh_token')
        if not token:
            raise RuntimeError('Sessão expirada. Execute novamente e faça login.')
        r = self.session.post(ORIGIN + '/keycloak/realms/SSPDS/protocol/openid-connect/token',
            data={'grant_type':'refresh_token','client_id':'cotic-status','refresh_token':token}, timeout=60)
        if r.status_code != 200:
            raise RuntimeError('Não foi possível renovar a sessão; faça login novamente.')
        data = r.json()
        self.user.update(data)
        self.user['expires_at'] = time.time() + data.get('expires_in', 60)
    def call(self, method, path, **kwargs):
        for attempt in range(6):
            if self.user.get('expires_at', float('inf')) < time.time() + 30:
                self.refresh()
            r = self.session.request(method, BASE + path,
                headers={'Authorization':'Bearer '+self.user['access_token'],'Accept':'application/json'},
                timeout=90, **kwargs)
            if r.status_code == 401:
                self.refresh()
                continue
            if r.status_code == 403:
                raise RuntimeError('A conta não tem permissão para esta consulta (403).')
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(min(60, 2 ** attempt * 2))
                continue
            r.raise_for_status()
            if 'json' not in r.headers.get('Content-Type',''):
                raise RuntimeError('Resposta não JSON: sessão ou endpoint mudou.')
            # JSON from this API must be UTF-8. Never silently replace invalid bytes.
            try:
                payload_text = r.content.decode('utf-8-sig', errors='strict')
            except UnicodeDecodeError as exc:
                raise RuntimeError('API retornou bytes invalidos para UTF-8; resposta nao gravada.') from exc
            if '\ufffd' in payload_text or '\\ufffd' in payload_text.lower():
                print(f'Aviso: API ja retornou caractere de substituicao em {path}; preservando o dado original.')
            return json.loads(payload_text)
        raise RuntimeError('Consulta falhou após seis tentativas.')
    def catalog(self, path):
        items, page = [], 0
        while True:
            data = self.call('GET', path, params={'page':page,'size':100,'sort':'name'})
            if not isinstance(data,dict) or not isinstance(data.get('content'),list):
                raise RuntimeError('Formato de catálogo inesperado.')
            items.extend(data['content'])
            if data['last']: return items
            page += 1

def authenticate():
    token = os.getenv('STATUS_ACCESS_TOKEN')
    if token:
        return {'access_token':token, 'refresh_token':os.getenv('STATUS_REFRESH_TOKEN')}
    cpf, password = os.getenv('STATUS_CPF'), os.getenv('STATUS_PASSWORD')
    if not cpf or not password:
        raise RuntimeError('Configure STATUS_CPF e STATUS_PASSWORD no .env.')
    import base64, hashlib, re, secrets
    from urllib.parse import urljoin, urlparse, parse_qs
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    state = secrets.token_urlsafe(32)
    redirect = 'http://spca.sspds.ce.gov.br/web/status'
    issuer = ORIGIN + '/keycloak/realms/SSPDS/protocol/openid-connect'
    with requests.Session() as session:
        response = session.get(issuer+'/auth',params={
            'client_id':'cotic-status','redirect_uri':redirect,'response_type':'code',
            'scope':'openid profile email','state':state,'nonce':secrets.token_urlsafe(32),
            'code_challenge':challenge,'code_challenge_method':'S256'},timeout=60)
        if response.status_code != 200:
            raise RuntimeError(f'Keycloak recusou o início do login (HTTP {response.status_code}).')
        match = re.search(r'"loginAction"\s*:\s*("(?:[^"\\]|\\.)*")',response.text)
        if not match:
            raise RuntimeError('Keycloak não apresentou loginAction; fluxo de login mudou.')
        action = urljoin(ORIGIN,json.loads(match.group(1)))
        if not action.startswith(ORIGIN+'/keycloak/'):
            raise RuntimeError('Destino de login inesperado.')
        response = session.post(action,data={'username':re.sub(r'\D','',cpf),'password':password,'credentialId':''},
            allow_redirects=False,timeout=60)
        code = None
        for _ in range(8):
            location = response.headers.get('Location')
            if not location:
                break
            location = urljoin(response.url,location)
            query = parse_qs(urlparse(location).query)
            if 'code' in query:
                if query.get('state') != [state] or location.split('?')[0] != redirect:
                    raise RuntimeError('Retorno de autenticação inconsistente.')
                code = query['code'][0]
                break  # Não navega para o callback HTTP; troca o código por HTTPS.
            if not location.startswith(ORIGIN+'/keycloak/'):
                raise RuntimeError('Redirecionamento de login inesperado.')
            response = session.get(location,allow_redirects=False,timeout=60)
        if not code:
            summary = re.search(r'"summary"\s*:\s*("(?:[^"\\]|\\.)*")',response.text)
            reason = json.loads(summary.group(1)) if summary else 'Verifique CPF/senha e MFA/CAPTCHA.'
            raise RuntimeError('Login recusado: '+reason)
        response = session.post(issuer+'/token',data={'grant_type':'authorization_code','client_id':'cotic-status',
            'redirect_uri':redirect,'code':code,'code_verifier':verifier},timeout=60)
        if response.status_code != 200:
            raise RuntimeError(f'Não foi possível obter o token (HTTP {response.status_code}).')
        user = response.json()
        if not user.get('access_token'):
            raise RuntimeError('Autenticação não retornou access_token.')
        user['expires_at'] = time.time()+user.get('expires_in',60)
        return user

def months(begin,end):
    while begin <= end:
        last = date(begin.year,begin.month,calendar.monthrange(begin.year,begin.month)[1])
        stop = min(last,end)
        yield begin,stop
        begin = stop + timedelta(days=1)

def save_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

import unicodedata
import mysql.connector
from dotenv import load_dotenv

# Estes nomes identificam cenários, não IDs. Os tipos são descobertos na API.
MAPEAMENTO_AIS = {208: 1, 210: 2, 209: 3, 214: 4, 215: 5, 213: 6, 207: 7, 212: 8, 211: 9, 217: 10, 227: 11, 216: 12, 224: 13, 226: 14, 225: 15, 221: 16, 222: 17, 223: 18, 218: 19, 228: 20, 219: 21, 220: 22, 2176640: 23, 2176643: 24, 2176644: 25}

CRIMINAL_SCENARIO = ('CVLI','CVP','ROUBO','FURTO','LESÃO CORPORAL','LATROCÍNIO',
                     'FEMINICÍDIO','HOMICÍDIO','TRÁFICO','MARIA DA PENHA','DISPARO DE ARMA')

def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFD',text.upper()) if unicodedata.category(c) != 'Mn')

def discover_crimes(client, catalog_types=None):
    environments = client.catalog('/environment')
    env = [e for e in environments if normalized(e['name']).strip() == 'FORTALEZA']
    if len(env) != 1: raise RuntimeError('Ambiente Fortaleza não identificado de forma única.')
    scenarios, page = [],0
    while True:
        data = client.call('GET','/scenario',params={'environment':env[0]['id'],'page':page,'size':100})
        scenarios.extend(data['content'])
        if data['last']: break
        page += 1
    extra = [x.strip() for x in os.getenv('STATUS_CENARIOS_EXTRA','').split('|') if x.strip()]
    chosen = [s for s in scenarios if any(normalized(word) in normalized(s['name']) for word in CRIMINAL_SCENARIO)
              or normalized(s['name']) in {normalized(x) for x in extra}]
    if not chosen: raise RuntimeError('Nenhum cenário criminal reconhecido; revise o catálogo.')
    ids, cvli_ids, cvp_ids, definitions = set(),set(),set(),[]
    for scenario in chosen:
        detail = client.call('GET','/scenario/'+str(scenario['id']))
        values = detail.get('eventTypes')
        if not isinstance(values,list) or not values: raise RuntimeError('Cenário sem tipos de eventos.')
        types = {int(v['id'] if isinstance(v,dict) else v) for v in values}
        ids.update(types)
        if 'CVLI' in normalized(scenario['name']): cvli_ids.update(types)
        if 'CVP' in normalized(scenario['name']): cvp_ids.update(types)
        definitions.append({'id':scenario['id'],'name':scenario['name'],'eventTypes':sorted(types),'sources':detail.get('sources')})
    # Existe um tipo direto para Fortaleza que nao integra a lista do cenario.
    # Consulta-lo tambem impede a perda silenciosa caso a SSPDS passe a usa-lo.
    if catalog_types is not None:
        for item in catalog_types:
            if normalized(str(item.get('name',''))).strip() == 'FORTALEZA - DISPARO DE ARMA':
                ids.add(int(item['id']))
        # O catalogo regional CVP e mais completo que o CVP historico Fortaleza:
        # Capital Leste contem 43 tipos, incluindo ROUBO DE VEICULO CARRO e
        # a nova natureza ROUBO TENTATIVA. A uniao e por ID, nao por registros.
        for region in ('CAPITAL LESTE', 'CAPITAL OESTE'):
            candidates = [e for e in environments if normalized(str(e.get('name',''))).strip() == region]
            if not candidates:
                print(f'Aviso: ambiente {region} nao disponivel; cobertura CVP requer revisao.')
                continue
            if len(candidates) != 1:
                raise RuntimeError(f'Ambiente {region} ambiguo.')
            matching = []
            region_page = 0
            while True:
                info = client.call('GET','/scenario',params={
                    'environment':candidates[0]['id'],'page':region_page,'size':100})
                if not isinstance(info,dict) or not isinstance(info.get('content'),list):
                    raise RuntimeError(f'Catalogo {region} mudou de formato.')
                matching.extend(s for s in info['content'] if normalized(str(s.get('name',''))).strip() == region+' - CVP')
                if info.get('last'): break
                region_page += 1
            if len(matching) != 1:
                raise RuntimeError(f'Cenario CVP {region} ausente/ambiguo.')
            extra = client.call('GET','/scenario/'+str(matching[0]['id']))
            extra_types = {int(v['id'] if isinstance(v,dict) else v) for v in extra.get('eventTypes',[])}
            if not extra_types:
                raise RuntimeError(f'Cenario CVP {region} sem tipos.')
            ids.update(extra_types)
            cvp_ids.update(extra_types)
            definitions.append({'id':matching[0]['id'],'name':matching[0]['name'],
                'eventTypes':sorted(extra_types),'sources':extra.get('sources'),
                'purpose':'CVP Fortaleza: tipos adicionais descobertos na Capital'})
    return sorted(ids),cvli_ids,cvp_ids,definitions

def prepare_db():
    db = mysql.connector.connect(host=os.getenv('MYSQL_HOST','localhost'),port=int(os.getenv('MYSQL_PORT','3306')),
        user=os.getenv('MYSQL_USER'),password=os.getenv('MYSQL_PASSWORD'),database=os.getenv('MYSQL_DATABASE'),
        charset='utf8mb4',collation='utf8mb4_general_ci',use_unicode=True,connection_timeout=30)
    cur = db.cursor(dictionary=True)
    cur.execute('''CREATE TABLE IF NOT EXISTS dados_status (
        id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY, id_evento BIGINT NOT NULL,
        nome_vitima VARCHAR(150), sexo VARCHAR(1), idade VARCHAR(10), tipo_evento VARCHAR(255),
        agencia VARCHAR(100), cidade VARCHAR(50), arma VARCHAR(100), data DATE, hora TIME,
        latitude DECIMAL(12,10), longitude DECIMAL(13,10), ais INT, consolidado VARCHAR(10),
        editar VARCHAR(50), excluir VARCHAR(50), tipo VARCHAR(10), area_faccao VARCHAR(50), bairro VARCHAR(100),
        UNIQUE KEY uk_id_evento(id_evento)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')
    # Guarda todo o JSON, inclusive campos que não cabem no esquema antigo.
    cur.execute('''CREATE TABLE IF NOT EXISTS dados_status_json (
        id_evento BIGINT NOT NULL PRIMARY KEY, dados LONGTEXT NOT NULL,
        atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')
    cur.execute('''CREATE TABLE IF NOT EXISTS dados_status_coletas (
        chave VARCHAR(64) NOT NULL PRIMARY KEY, total BIGINT NOT NULL,
        concluido_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')
    cur.execute('SHOW INDEX FROM dados_status')
    index_rows = cur.fetchall()
    indexes = {}
    for row in index_rows:
        if row['Non_unique'] == 0: indexes.setdefault(row['Key_name'],[]).append(row['Column_name'])
    indexed_event_id = any(row['Column_name']=='id_evento' and int(row['Seq_in_index'])==1 for row in index_rows)
    if not indexed_event_id:
        print('ALERTA DE DESEMPENHO: id_evento sem indice; carga estadual pode ser muito lenta. Consulte a proposta de indice antes de reprocessar anos.')
    has_unique = ['id_evento'] in indexes.values()
    cur.execute('SHOW COLUMNS FROM dados_status')
    columns = {r['Field']:r['Type'] for r in cur.fetchall()}
    needed = {'id_evento','nome_vitima','sexo','idade','tipo_evento','agencia','cidade','arma','data','hora','latitude','longitude','ais','bairro','consolidado','tipo'}
    if not needed <= columns.keys(): raise RuntimeError('Tabela dados_status não possui o esquema esperado.')
    columns['_has_unique'] = has_unique
    cur.execute("SELECT GET_LOCK(CONCAT(DATABASE(), ':dados_status_importacao'), 0) AS acquired")
    if cur.fetchone()['acquired'] != 1:
        cur.close()
        db.close()
        raise RuntimeError('Outra importação está em execução neste banco.')
    if not has_unique:
        print('id_evento sem UNIQUE: consulta por ID antes de inserir/atualizar; esquema preservado.')
    cur.execute('SELECT '+','.join('`'+k+'`' for k in FIELDS)+' FROM dados_status')
    columns['_duplicate_guard'] = DuplicateGuard(cur.fetchall(), Path(__file__).resolve().with_name('status_duplicidades.jsonl'))
    return db,cur,columns

from functools import lru_cache

@lru_cache(maxsize=1)
def verified_ais_mapping():
    """Verified on SSPDS Status 2026-10-09; never infer IDs by arithmetic."""
    path = Path(__file__).resolve().with_name('ais_id_mapping_verified.json')
    data = json.loads(path.read_text(encoding='utf8'))
    mapping = {int(k):int(v) for k,v in data['mapping'].items()}
    if len(mapping)!=34 or set(mapping.values())!=set(range(1,35)):
        raise RuntimeError('Tabela AIS verificada ausente/inconsistente.')
    return mapping


def resolve_ais_number(event):
    """Store actual AIS number, not SSPDS's internal database ID.

    Confirmed aisName takes precedence over unverified legacy identifiers.
    If both a current verified ID and a label exist, reject contradictions.
    """
    import re
    raw = event.get('ais')
    if isinstance(raw,dict):
        raw = raw.get('id')
    try:
        raw_id = int(raw)
    except (ValueError,TypeError):
        raw_id = None
    mapping = verified_ais_mapping()
    current = mapping.get(raw_id)
    display = normalized(str(event.get('aisName') or '')).strip()
    match = re.fullmatch(r'AIS\s*0*([1-9][0-9]?)',display)
    label = int(match.group(1)) if match and int(match.group(1))<=34 else None
    if current is not None and label is not None and label!=current:
        raise RuntimeError('Divergencia entre AIS interna e aisName do evento SSPDS.')
    if label is not None:
        return label
    if current is not None:
        return current
    if raw_id is None:
        return None
    if 1<=raw_id<=34:
        return raw_id
    return MAPEAMENTO_AIS.get(raw_id)


def save_event(cur,event,columns,cvli_ids,cvp_ids,municipios):
    eid = int(event['id'])
    city_field = event.get('city')
    if isinstance(city_field,dict): city_field = city_field.get('id')
    try: city_id = int(city_field)
    except (ValueError,TypeError): raise RuntimeError(f'Evento {eid} sem ID de municipio valido.')
    if city_id not in municipios:
        raise RuntimeError(f'Evento {eid}: municipio {city_id} ausente do catalogo SSPDS.')
    city_name = municipios[city_id]
    city_listing = event.get('cityName')
    if city_listing and '\ufffd' not in str(city_listing) and normalized(str(city_listing)) != normalized(city_name):
        raise RuntimeError(f'Evento {eid}: municipio diverge entre listagem e detalhe.')
    event_type = event.get('eventType')
    if isinstance(event_type,dict): event_type = event_type.get('id')
    category = classify_event(event_type, event.get('eventTypeName'), cvli_ids, cvp_ids)
    sex = str(event.get('victimSex') or '').upper()
    agency = event.get('agencyName') or event.get('agency')
    if isinstance(agency,dict): agency = agency.get('name') or agency.get('id')
    ais = resolve_ais_number(event)
    # Geographic bairro is defined by the official Fortaleza polygon, not
    # inferred from AIS or a reverse-geocoding web service.
    bairro = bairro_fortaleza(event.get('latitude'), event.get('longitude')) if normalized(city_name).strip() == 'FORTALEZA' else None
    row = {'id_evento':eid,'nome_vitima':event.get('victimName') or None,'sexo':sex[:1] or None,
        'idade':event.get('victimAge') if event.get('victimAge') != '' else None,'tipo_evento':event.get('eventTypeName'),'agencia':agency,'cidade':city_name,
        'arma':event.get('crimeWeapon') or None,'data':event.get('crimeDate'),'hora':event.get('crimeHour'),
        'latitude':event.get('latitude'),'longitude':event.get('longitude'),'ais':ais,'bairro':bairro,
        'consolidado':None if event.get('consolidated') is None else ('Sim' if event['consolidated'] else 'Não'),
        'tipo':category}
    # Compatibilidade com larguras do banco legado; JSON separado mantém conteúdo integral.
    import re
    for key,value in row.items():
        match = re.match(r'(?:var)?char\((\d+)\)',columns[key])
        if value is not None and match: row[key] = str(value)[:int(match.group(1))]
    guard = columns['_duplicate_guard']
    guard.check(row)
    keys = list(row)
    if columns['_has_unique']:
        cur.execute('INSERT INTO dados_status ('+','.join('`'+k+'`' for k in keys)+') VALUES ('+','.join(['%s']*len(keys))+') ON DUPLICATE KEY UPDATE '+
            ','.join('`'+k+'`=COALESCE(VALUES(`'+k+'`),`'+k+'`)' for k in keys if k != 'id_evento'),tuple(row.values()))
    else:
        cur.execute('SELECT id FROM dados_status WHERE id_evento=%s LIMIT 2 FOR UPDATE',(eid,))
        matches = cur.fetchall()
        if len(matches) > 1:
            raise RuntimeError(f'id_evento {eid} já está duplicado no banco; revise os registros existentes.')
        if matches:
            update_keys = [k for k in keys if k != 'id_evento' and row[k] is not None]
            cur.execute('UPDATE dados_status SET '+','.join('`'+k+'`=%s' for k in update_keys)+' WHERE id=%s',
                tuple(row[k] for k in update_keys)+(matches[0]['id'],))
        else:
            cur.execute('INSERT INTO dados_status ('+','.join('`'+k+'`' for k in keys)+') VALUES ('+','.join(['%s']*len(keys))+')',tuple(row.values()))
    cur.execute('INSERT INTO dados_status_json (id_evento,dados) VALUES (%s,%s) ON DUPLICATE KEY UPDATE dados=VALUES(dados)',
        (eid,json.dumps(event,ensure_ascii=False)))
    previous = guard.rows.get(eid, {})
    guard.record({**previous, **{k:v for k,v in row.items() if v is not None}})

def build_occurrence_body(begin,end,type_id,city_filter=None):
    body = {'eventTypesId':int(type_id),
            'dateFilter':{'beginDate':str(begin),'endDate':str(end)}}
    if city_filter is not None:body['cityId']=int(city_filter)
    return body

def main():
    load_dotenv(Path(__file__).resolve().with_name('.env'))
    today = date.today()
    try: begin_default = today.replace(year=today.year-5)
    except ValueError: begin_default = today.replace(year=today.year-5,day=28)
    ap = argparse.ArgumentParser(description='Ocorrencias SSPDS do Ceara inteiro para MySQL; Fortaleza opcional.')
    ap.add_argument('--inicio',type=date.fromisoformat,default=date.fromisoformat(os.getenv('STATUS_BEGIN_DATE',str(begin_default))))
    ap.add_argument('--fim',type=date.fromisoformat,default=date.fromisoformat(os.getenv('STATUS_END_DATE',str(today))))
    ap.add_argument('--reprocessar',action='store_true',help='Reconsulta meses concluídos e atualiza por ID.')
    ap.add_argument('--validar-fonte',action='store_true',help='Consulta apenas cobertura dos eventos, sem abrir nem alterar o MySQL.')
    ap.add_argument('--somente-cvli-cvp',action='store_true',default=True,help='Escopo padrao: CVLI e CVP em todo o Ceara.')
    ap.add_argument('--todos-cenarios',action='store_false',dest='somente_cvli_cvp',help='Modo legado de mais categorias; sujeito ao bloqueio de integridade dos disparos.')
    ap.add_argument('--somente-fortaleza',action='store_true',help='Limita explicitamente a consulta ao municipio de Fortaleza; sem essa opcao, coleta o Ceara inteiro.')
    ap.add_argument('--confirmar-gravacao',action='store_true',help='Exige aprovação explícita antes de alterar o MySQL; após conclusão exporta base local auditada.')
    ap.add_argument('--apenas-exportar-local',action='store_true',help='Somente lê MySQL e pré-visualiza publicação no CSV local (sem consultar SSPDS).')
    ap.add_argument('--aplicar-local',action='store_true',help='Com --apenas-exportar-local, publica o CSV local verificado.')
    args = ap.parse_args()
    if args.inicio > args.fim: ap.error('Período inválido.')
    if args.aplicar_local and not args.apenas_exportar_local:
        ap.error('--aplicar-local exige --apenas-exportar-local.')
    if args.apenas_exportar_local:
        from publish_local import export_from_mysql
        result=export_from_mysql(apply=args.aplicar_local)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if not args.validar_fonte and not args.confirmar_gravacao:
        ap.error('Sem --confirmar-gravacao, só é permitido --validar-fonte ou --apenas-exportar-local. Não houve escrita.')
    client = Client(authenticate())
    city_catalog = client.catalog('/city')
    municipios = {int(c['id']):str(c['name']) for c in city_catalog}
    if len(municipios) != len(city_catalog) or len(municipios) < 180:
        raise RuntimeError('Catalogo municipal SSPDS incompleto ou com IDs duplicados.')
    city_matches = [c for c in city_catalog if normalized(c['name']).strip() == 'FORTALEZA']
    if len(city_matches) != 1: raise RuntimeError('Município Fortaleza não encontrado.')
    city = city_matches[0]
    city_filter = int(city['id']) if args.somente_fortaleza else None
    all_types = client.catalog('/event/type')
    ids,cvli_ids,cvp_ids,definitions = discover_crimes(client, all_types)
    if args.somente_cvli_cvp:
        ids = sorted(set(cvli_ids)|set(cvp_ids))
        definitions = [d for d in definitions if 'CVLI' in normalized(d['name']) or 'CVP' in normalized(d['name'])]
    selected_types = [t for t in all_types if int(t['id']) in ids]
    if len(selected_types) != len(ids): raise RuntimeError('Cenário aponta tipos ausentes no catálogo.')
    # Gate sempre antes do MySQL e antes de marcar consultas vazias como concluídas.
    if args.somente_cvli_cvp:
        coverage = check_cvli_cvp_coverage(client,city_filter,all_types,cvli_ids,cvp_ids,args.fim)
    else:
        coverage = check_status_coverage(client,city_filter,all_types,cvli_ids,definitions,args.fim)
    coverage_path = Path(__file__).resolve().with_name('status_validacao_fontes.json')
    save_json(coverage_path, coverage)
    print(f"Cobertura SSPDS: {coverage['status']}; disparos={coverage.get('total_disparos_paginado', 'n/a')}; CVLI controle={coverage.get('total_cvli_controle', 'n/a')}")
    invalid_coverage = coverage['status'] in ('lacuna_disparos','divergencia_de_endpoints','inconclusivo_sem_controle','lacuna_cvli_cvp')
    if args.validar_fonte:
        print(f'Validação somente leitura gravada em {coverage_path}')
        if invalid_coverage:
            raise RuntimeError('Validação detectou lacuna na SSPDS; nenhum banco foi alterado.')
        return
    if invalid_coverage:
        raise RuntimeError('Coleta bloqueada: qualidade da fonte SSPDS não verificada. Execute --validar-fonte e confira status_validacao_fontes.json; nenhum mês foi marcado como concluído.')
    report_path = Path(__file__).resolve().with_name('status_ultima_coleta.json')
    report = {'inicio':str(args.inicio),'fim':str(args.fim),'completo':False,
        'filtro_municipio':city if args.somente_fortaleza else None,
        'municipios_catalogados':len(municipios),
        'cenarios':definitions,'tipos':selected_types,'meses':[],
        'validacao_fonte': {'status':coverage['status'],'periodo_inicio':coverage.get('inicio'),'periodo_fim':coverage.get('fim')},
        'escopo':('CVLI/CVP Ceara, armazenados por municipio oficial; uniao de tipos sem duplicacao.' if args.somente_cvli_cvp else
                  'Ceara: uniao dos tipos de cenarios criminais reconhecidos, municipio por evento.')}
    save_json(report_path,report)
    print(f"{'Fortaleza' if args.somente_fortaleza else 'Ceara inteiro'}: {len(ids)} tipos selecionados em {len(definitions)} cenarios; {len(municipios)} municipios no catalogo.")
    import hashlib
    db,cur,columns = prepare_db()
    try:
        for begin,end,type_id in ((b,e,t) for b,e in months(args.inicio,args.fim) for t in ids):
            body = build_occurrence_body(begin,end,type_id,city_filter)
            key = hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()
            cur.execute('SELECT total FROM dados_status_coletas WHERE chave=%s',(key,))
            done = cur.fetchone()
            if done and not args.reprocessar:
                report['meses'].append({'inicio':str(begin),'fim':str(end),'total':done['total'],'retomado':True,'eventType':type_id})
                continue
            seen,expected,page = set(),None,0
            while True:
                data = client.call('POST','/event/occurrences',params={'page':page,'size':100,'sort':'id,asc'},json=body)
                if not isinstance(data,dict) or not isinstance(data.get('content'),list): raise RuntimeError('Formato de resposta mudou.')
                if expected is None: expected = data['totalElements']
                if expected != data['totalElements'] or data.get('number') != page:
                    raise RuntimeError('Base mudou ou paginação inconsistente. Reexecute este mês.')
                for listing in data['content']:
                    eid = listing.get('id')
                    if eid is None or eid in seen: raise RuntimeError('ID ausente ou duplicado na paginação.')
                    if not begin <= date.fromisoformat(listing['crimeDate'][:10]) <= end: raise RuntimeError('Filtro de data não aplicado.')
                    detail = client.call('GET','/event/'+str(eid))
                    if detail.get('id') != eid or detail.get('eventType') != type_id:
                        raise RuntimeError('Detalhe fora dos filtros ou classificação alterada durante coleta.')
                    detail_city = detail.get('city')
                    if isinstance(detail_city,dict):detail_city = detail_city.get('id')
                    if detail_city is None or int(detail_city) not in municipios:
                        raise RuntimeError('Evento de municipio nao catalogado na SSPDS.')
                    if city_filter is not None and int(detail_city) != city_filter:
                        raise RuntimeError('Filtro municipal nao aplicado pela SSPDS.')
                    event = {**listing,**detail}
                    save_event(cur,event,columns,cvli_ids,cvp_ids,municipios)
                    seen.add(eid)
                    time.sleep(0.15)
                db.commit()
                print(f'{begin} a {end}, tipo {type_id}: {len(seen)}/{expected}')
                if data['last']: break
                if not data['content']: raise RuntimeError('Página vazia antes do fim.')
                page += 1
                time.sleep(0.35)
            if len(seen) != expected: raise RuntimeError('Total coletado diverge da API.')
            cur.execute('INSERT INTO dados_status_coletas (chave,total) VALUES (%s,%s) ON DUPLICATE KEY UPDATE total=VALUES(total),concluido_em=CURRENT_TIMESTAMP',(key,expected))
            db.commit()
            report['meses'].append({'inicio':str(begin),'fim':str(end),'total':expected,'retomado':False,'eventType':type_id})
            save_json(report_path,report)
        report.update(completo=True,total=sum(m['total'] for m in report['meses']))
        save_json(report_path,report)
        print(f'Concluído: {report["total"]} ocorrências no recorte; MySQL dados_status atualizado.')
    except Exception:
        db.rollback()
        raise
    finally:
        cur.execute("SELECT RELEASE_LOCK(CONCAT(DATABASE(), ':dados_status_importacao'))")
        cur.fetchall()
        cur.close()
        db.close()
    # Only after all DB batches were committed and the report was marked complete.
    # Export source-provenanced CVLI/CVP as an independent, non-PII local STAGING file.
    from publish_local import export_from_mysql
    publication=export_from_mysql(apply=True)
    print('CSV SSPDS local atualizado:',publication['verified_rows'],
          'registros com prova na API, SHA-256:',publication['sha256'][:16])

if __name__ == '__main__':
    try: main()
    except (RuntimeError,requests.RequestException,mysql.connector.Error) as e:
        raise SystemExit(f'Coleta interrompida: {e}')
