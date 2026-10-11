"""R6.19 geometric quality audit, local STATUS only (no XLSX/MySQL).

Samples 2025 Jan..2026 Sep, 21x2 complete API paginated block manifests.
Counts only; no per-cell, per-event, name, address or risk export.
Spatial projection of coordinates into stable official 121 bairros.
Missing or ambiguous geometry is NOT redistributed to neighbors.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json
import numpy as np
from shapely.geometry import shape,Point
from shapely.strtree import STRtree

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/"data/raw/status_direto/fontes"
GEO=ROOT/"data/geography/fortaleza_bairros_oficiais.geojson"
OUT=ROOT/"data/runtime/research/r619_status_geo_readiness_2025_2026.json"
MONTHS=[f"{year}-{mo:02d}" for year,lim in ((2025,12),(2026,9))
        for mo in range(1,lim+1)]
CATEGORIES=("CVLI","CVP")

def geography():
    data=json.loads(GEO.read_text(encoding="utf8"))["features"]
    if len(data)!=121:raise ValueError("Official geography not 121 bairros")
    polys=[shape(obj["geometry"]) for obj in data]
    if any(not p.is_valid or p.area<=0 for p in polys):
        raise ValueError("Invalid geographic polygons")
    return polys,STRtree(polys)

def read_blocks(*,categories=CATEGORIES):
    polys,tree=geography()
    results={}
    audit=[]
    seen={c:set() for c in categories}
    for category in categories:
        for month in MONTHS:
            file=DIR/category/(month+".jsonl")
            meta=DIR/category/(month+".meta.json")
            if not (file.is_file() and meta.is_file()):
                raise ValueError(f"Missing certified API traversal {category}/{month}")
            record=json.loads(meta.read_text(encoding="utf8"))
            if record.get("category")!=category or not record.get("api_pagination_verified"):
                raise ValueError("File does not have validated API provenance")
            blob=file.read_bytes()
            if hashlib.sha256(blob).hexdigest()!=record["sha256"]:
                raise ValueError(f"Corrupt block {category} {month}")
            lines=blob.splitlines()
            if len(lines)!=record["rows"]:raise ValueError("Month file count mismatch")
            within=np.zeros(len(polys),dtype=np.int32)
            stats={"category":category,"month":month,
                  "total_api":len(lines),"coordinates_missing":0,
                  "coordinates_outside_121_polygons":0,
                  "coordinates_ambiguous":0,
                  "assigned_to_bairro":0,
                  "duplicate_id_hash":0,
                  "geojson_source_sha256":hashlib.sha256(GEO.read_bytes()).hexdigest(),
                  "API_coverage_officially_certified":False}
            for line in lines:
                row=json.loads(line)
                if row.get("source_code")!={"CVLI":202,"CVP":204}[category]:
                    raise ValueError("Unmatched category source")
                if row["crime_date"][:7]!=month:
                    raise ValueError("Mismatched month in source")
                h=row["event_sha256"]
                if h in seen[category]:
                    stats["duplicate_id_hash"]+=1
                    raise ValueError("Duplicate ID observed across months")
                seen[category].add(h)
                lat,lon=row.get("latitude"),row.get("longitude")
                if lat is None or lon is None:
                    stats["coordinates_missing"]+=1
                    continue
                point=Point(float(lon),float(lat))
                candidates=tree.query(point)
                hits=[int(i) for i in candidates if polys[int(i)].covers(point)]
                if len(hits)==0:
                    stats["coordinates_outside_121_polygons"]+=1
                elif len(hits)>1:
                    stats["coordinates_ambiguous"]+=1
                else:
                    within[hits[0]]+=1
                    stats["assigned_to_bairro"]+=1
            stats["assigned_fraction"]=round(stats["assigned_to_bairro"]/len(lines),6) if lines else 0
            results[(category,month)]=within
            audit.append(stats)
    return results,audit

def report(save=True):
    _,audit=read_blocks()
    summary={}
    for cat in CATEGORIES:
        summary[cat]={}
        for year,through in ((2025,12),(2026,9)):
            rows=[r for r in audit if r["category"]==cat and r["month"].startswith(str(year))]
            assert len(rows)==through
            keys=("total_api","coordinates_missing","coordinates_outside_121_polygons",
                  "coordinates_ambiguous","assigned_to_bairro","duplicate_id_hash")
            numbers={k:sum(r[k] for r in rows) for k in keys}
            numbers["fraction_assigned_to_121_bairros"]=round(
                numbers["assigned_to_bairro"]/numbers["total_api"],6)
            summary[cat][str(year)]=numbers
    doc={"schema":"R619_STATUS_DIRECT_GEO_READINESS_V1",
        "status":"STATUS_API_OBSERVED_EVENTS_ONLY, NOT VERIFIED CVP COMPLETENESS",
        "periods":MONTHS,
        "reference_geojson_SHA256":hashlib.sha256(GEO.read_bytes()).hexdigest(),
        "by_category_year":summary,
        "month_diagnostics":audit,
        "no_MySQL_or_SSPDS_sources_merged":True,
        "source_versions":"Status API sourcesId 202|204",
        "2026_partial_calendar_ends_September_30":True,
        "no_per_bairro_risk_outputs":True,
        "2027_holdout_unread":True}
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding="utf8")
    return doc

if __name__=="__main__":
    record=report()
    print(json.dumps(record["by_category_year"],ensure_ascii=False))
