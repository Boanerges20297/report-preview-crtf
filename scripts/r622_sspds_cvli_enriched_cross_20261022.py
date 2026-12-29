"""Read-only SSPDS official CVLI workbook vs enriched CSV, aggregated; no personal data outputs."""
from pathlib import Path
from collections import Counter
from datetime import datetime,timedelta
import zipfile, xml.etree.ElementTree as ET, re, json
import pandas as pd
ROOT=Path.cwd()
XLSX=ROOT/'data/raw/sspds_publicacoes/CVLI_2009_a_2025.xlsx'
CSV=ROOT.parent/'Report Preview/data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv'
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def official():
 month=Counter();day=Counter();nature=Counter();time_types=Counter()
 with zipfile.ZipFile(XLSX) as z:
  ss=[]
  if 'xl/sharedStrings.xml' in z.namelist():
   with z.open('xl/sharedStrings.xml') as fp:
    for _,node in ET.iterparse(fp,events=('end',)):
     if node.tag.endswith('}si'):
      ss.append(''.join(q.text or '' for q in node.iter() if q.tag.endswith('}t')))
      node.clear()
  with z.open('xl/worksheets/sheet1.xml') as fp:
   for _,row in ET.iterparse(fp,events=('end',)):
    if not row.tag.endswith('}row'): continue
    if row.get('r')=='1':row.clear();continue
    cells={}
    for cell in row.findall('m:c',NS):
     m=re.match('[A-Z]+',cell.get('r',''))
     if not m or m.group(0) not in ('A','C','D','E'):continue
     val=cell.find('m:v',NS)
     raw='' if val is None else val.text or ''
     if cell.get('t')=='s' and raw:raw=ss[int(raw)]
     elif cell.get('t')=='inlineStr':
      raw=''.join(x.text or '' for x in cell.iter() if x.tag.endswith('}t'))
     cells[m.group(0)]=str(raw)
    if cells.get('A','').strip().casefold() in ('fortaleza','fortaleza-ce'):
     try:date=datetime(1899,12,30)+timedelta(days=float(cells.get('D','')))
     except (ValueError,OverflowError):row.clear();continue
     if 2022<=date.year<=2025:
      key=date.strftime('%Y-%m-%d')
      day[key]+=1;month[key[:7]]+=1
      nature[(date.year,cells.get('C',''))]+=1
      val=cells.get('E','');time_types['frac' if re.fullmatch(r'0\\.\\d+',val) else ('integer' if val.isdigit() else 'other')]+=1
    row.clear()
 return month,day,nature,time_types
def enriched():
 d=pd.read_csv(CSV,usecols=['cidade','data','tipo','qtd_mortes','bairro','latitude','longitude','hora','id_evento','tipo_evento'],low_memory=False)
 d=d[(d.cidade.astype(str).str.strip().str.upper()=='FORTALEZA')&(d.tipo.astype(str).str.strip().str.lower()=='cvli')].copy()
 d['data']=pd.to_datetime(d['data'],errors='coerce')
 d=d[d['data'].dt.year.between(2022,2025)].copy()
 d['ym']=d['data'].dt.strftime('%Y-%m')
 d['date']=d['data'].dt.strftime('%Y-%m-%d')
 d['death_1']=pd.to_numeric(d.qtd_mortes,errors='coerce').fillna(0)
 g=d.groupby(['data','bairro','latitude','longitude','hora'],dropna=False).size().reset_index(name='n')
 g['ym']=g['data'].dt.strftime('%Y-%m')
 monthly=d.groupby('ym').agg(rows=('id_evento','size'),unique_id=('id_evento','nunique'),death_flag=('death_1','sum'),flagged=('qtd_mortes','count')).join(g.groupby('ym').size().rename('unique_spacetime'))
 daily=d.groupby('date').agg(rows=('id_evento','size'),death_flag=('death_1','sum')).join(g.assign(date=g['data'].dt.strftime('%Y-%m-%d')).groupby('date').size().rename('unique_spacetime'))
 return monthly,daily,d
def main():
 m,dy,nature,tt=official()
 em,ed,data=enriched()
 allm=sorted(set(m)|set(em.index))
 records=[]
 for ym in allm:
  r=em.loc[ym] if ym in em.index else None
  row={'ym':ym,'official_sspds_victim_rows':int(m[ym])}
  for col in ('rows','unique_id','death_flag','flagged','unique_spacetime'):
   row['enriched_'+col]=int(r[col]) if r is not None else 0
  row['diff_raw_minus_official']=row['enriched_rows']-row['official_sspds_victim_rows']
  row['diff_death_flag_minus_official']=row['enriched_death_flag']-row['official_sspds_victim_rows']
  row['diff_unique_spacetime_minus_official']=row['enriched_unique_spacetime']-row['official_sspds_victim_rows']
  records.append(row)
 monthly=pd.DataFrame(records)
 daily=[]
 for key in sorted(set(dy)|set(ed.index)):
  r=ed.loc[key] if key in ed.index else None
  daily.append({'date':key,'official':dy[key],
    'raw':int(r['rows']) if r is not None else 0,
    'death_flag':int(r['death_flag']) if r is not None else 0,
    'unique_spacetime':int(r['unique_spacetime']) if r is not None else 0})
 daily=pd.DataFrame(daily);daily['year']=daily.date.str[:4]
 out=ROOT/'data/runtime/research/sspds_cvli_enriched_cross_20261022'
 out.mkdir(parents=True,exist_ok=True)
 monthly.to_csv(out/'fortaleza_2022_2025_monthly_comparison.csv',index=False,encoding='utf-8-sig')
 daily.to_csv(out/'fortaleza_2022_2025_daily_aggregate_comparison.csv',index=False,encoding='utf-8-sig')
 print('===YEAR COMPARISON===')
 monthly['year']=monthly.ym.str[:4]
 print(monthly.groupby('year').sum(numeric_only=True).to_string())
 print('===YEAR MONTH MISMATCH===')
 print(monthly[(monthly.ym.str[:4].isin(['2023','2024','2025'])) &
              (monthly.diff_death_flag_minus_official!=0)][['ym','official_sspds_victim_rows','enriched_rows','enriched_death_flag','enriched_unique_spacetime','diff_death_flag_minus_official']].to_string(index=False))
 print('===DAY AGREEMENT 2023-2025===')
 for year,x in daily.groupby('year'):
  print(year,'days',len(x),'death_equals_official',int((x.official==x.death_flag).sum()),
        'raw_equals_official',int((x.official==x.raw).sum()),
        'uniques_equals_official',int((x.official==x.unique_spacetime).sum()),
        'daily_death_abs_error',int((x.official-x.death_flag).abs().sum()),
        'daily_raw_abs_error',int((x.official-x.raw).abs().sum()),
        'death_missing_days',int(((x.official>0)&(x.death_flag==0)).sum()))
 print('===OFFICIAL NATURE YEARLY===')
 for year in (2022,2023,2024,2025):
  print(year,dict((n,c) for (y,n),c in nature.items() if y==year))
 print('OFFICIAL_HOUR_FORMAT',tt)
 print('OUTPUT',str(out))
if __name__=='__main__':main()
