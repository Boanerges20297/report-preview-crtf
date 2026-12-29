"""Cross 2026 Status CVLI only, no identifiers or person-level outputs."""
from pathlib import Path
import pandas as pd
import json
from collections import Counter
base=Path('data/raw/status_direto/fontes/CVLI')
raw=Path('../Report Preview/data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv')
d=pd.read_csv(raw,usecols=['cidade','data','tipo','qtd_mortes','bairro','latitude','longitude','hora','id_evento'],low_memory=False)
d=d[(d.cidade.astype(str).str.upper().str.strip()=='FORTALEZA')&(d.tipo.astype(str).str.lower()=='cvli')].copy()
d['data']=pd.to_datetime(d.data,errors='coerce')
d=d[d.data.dt.year==2026].copy()
d['month']=d.data.dt.strftime('%Y-%m')
d['date']=d.data.dt.strftime('%Y-%m-%d')
d['death']=pd.to_numeric(d.qtd_mortes,errors='coerce').fillna(0)
g=d.groupby(['data','bairro','latitude','longitude','hora'],dropna=False).size().reset_index(name='n')
g['month']=g.data.dt.strftime('%Y-%m')
rawmonth=d.groupby('month').agg(raw=('id_evento','size'),death=('death','sum')).join(g.groupby('month').size().rename('unique_space_time'))
day=d.groupby('date').agg(raw=('id_evento','size'),death=('death','sum'))
month_off=Counter();date_off=Counter()
for f in sorted(base.glob('2026-??.jsonl')):
 with f.open(encoding='utf8') as fp:
  for line in fp:
   if not line.strip():continue
   r=json.loads(line)
   date=str(r.get('crime_date',''))[:10]
   if not date.startswith('2026-'):continue
   month_off[date[:7]]+=1
   date_off[date]+=1
out=[]
for ym in sorted(set(month_off)|set(rawmonth.index)):
 row=rawmonth.loc[ym] if ym in rawmonth.index else None
 out.append({'month':ym,'official_status_cvli':int(month_off[ym]),
             'enriched_rows':int(row.raw) if row is not None else 0,
             'enriched_qtd_mortes':int(row.death) if row is not None else 0,
             'enriched_unique_spacetime':int(row.unique_space_time) if row is not None else 0})
month=pd.DataFrame(out)
print('===2026 MONTHLY===')
print(month.to_string(index=False))
print('===2026 JAN-SEP TOTALS===')
print(month[month.month.le('2026-09')].sum(numeric_only=True).to_dict())
diff=[]
for date in sorted(set(date_off)|set(day.index)):
 if not date.startswith('2026-') or date[:7]>'2026-09':continue
 a=int(date_off[date]);b=day.loc[date] if date in day.index else None
 diff.append({'official':a,'raw':int(b.raw) if b is not None else 0,
              'flagged':int(b.death) if b is not None else 0})
df=pd.DataFrame(diff)
print('===2026 DAILY AGREEMENT===')
print('days',len(df),'raw_equal',int((df.official==df.raw).sum()),
      'flagged_equal',int((df.official==df.flagged).sum()),
      'flagged_abs_error',int((df.official-df.flagged).abs().sum()),
      'raw_abs_error',int((df.official-df.raw).abs().sum()))
outdir=Path('data/runtime/research/sspds_cvli_enriched_cross_20261022')
month.to_csv(outdir/'fortaleza_2026_status_monthly_comparison.csv',index=False,encoding='utf-8-sig')
