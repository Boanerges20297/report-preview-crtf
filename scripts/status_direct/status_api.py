"""Vendored API-only clone from _status. NO MYSQL and NO CREDENTIALS.

Used by status_collector.py. Regenerate with vendor_connector.py.
"""
import argparse,calendar,json,os,time,requests,unicodedata
from datetime import date,timedelta
from pathlib import Path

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

def build_occurrence_body(begin,end,type_id,city_filter=None):
    body = {'eventTypesId':int(type_id),
            'dateFilter':{'beginDate':str(begin),'endDate':str(end)}}
    if city_filter is not None:body['cityId']=int(city_filter)
    return body
