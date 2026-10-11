"""Preserve a municipality polygon for SP (IBGE API), not district map.

Retrieval date is current 2026 snapshot; geometry cannot be silently
assumed identical in earlier historical years. No sensitive positions.
"""
from pathlib import Path
import requests,json,hashlib
from shapely.geometry import shape
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/raw/sspds_sp_publico/IBGE_3550308_snapshot_20261010.geojson"
URL="https://servicodados.ibge.gov.br/api/v3/malhas/municipios/3550308?formato=application/vnd.geo+json"
if OUT.exists():
    b=OUT.read_bytes()
else:
    r=requests.get(URL,timeout=35)
    r.raise_for_status()
    b=r.content
    d=json.loads(b)
    if d.get("type")!="FeatureCollection" or len(d.get("features",[]))!=1:
        raise ValueError("Unexpected municipality geometry")
    if not shape(d["features"][0]["geometry"]).is_valid:raise ValueError("Invalid IBGE polygon")
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_bytes(b)
doc=json.loads(b)
poly=shape(doc["features"][0]["geometry"])
print(json.dumps({"source":URL,"saved":str(OUT.relative_to(ROOT)),
 "sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b),
 "feature_count":len(doc["features"]),"valid":poly.is_valid,
 "shape_type":poly.geom_type,"bounds_WGS84":list(poly.bounds),
 "area_degrees2_approx":poly.area,
 "warning":"Municipal perimeter only, not 96 district or bairro boundaries"},ensure_ascii=False),flush=True)
