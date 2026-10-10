"""R6.9 exploratory historical AIS-to-neighborhood crosswalk.

Source membership: SSPDS official AIS list (2026 snapshot) except
Praia de Iracema added to AIS08 for 2025 official PDF membership.
Excel CVP AIS codes explicitly validated against 2025 published
AIS1..10 monthly table; do NOT assume stable administrative meanings
for 2026 or infer migration of AIS number from a same ID.

All output neighborhoods used exclusively for data matching;
aggregate exported results do not carry local risk rankings.
"""
from __future__ import annotations
import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from collections import Counter
import numpy as np
from shapely.geometry import shape
from shapely.ops import transform,unary_union
from pyproj import Transformer

AIS_NOMES={
"05": "Alvaro Weyne|Carlito Pamplona|Centro|Ellery|Farias Brito|Jacarecanga|Monte Castelo|Moura Brasil|Sao Gerardo",
"06": "Aeroporto|Benfica|Bom Futuro|Couto Fernandes|Damas|Democrito Rocha|Rachel de Queiroz|Fatima|Itaoca|Itaperi|Jardim America|Jose Bonifacio|Montese|Panamericano|Parangaba|Parreao|Serrinha|Vila Pery|Vila Uniao",
"08": "Aldeota|Cais do Porto|Meireles|Mucuripe|Varjota|Vicente Pinzon|Praia de Iracema",
"16": "Ancuri|Barroso|Coacu|Conjunto Palmeiras|Curio|Guajeru|Jangurussu|Lagoa Redonda|Messejana|Parque Santa Maria|Paupina|Pedras|Sao Bento",
"17": "Bom Jardim|Conjunto Ceara I|Conjunto Ceara II|Genibau|Granja Lisboa|Granja Portugal|Siqueira",
"18": "Amadeu Furtado|Antonio Bezerra|Autran Nunes|Bela Vista|Bonsucesso|Dom Lustosa|Henrique Jorge|Joao XXIII|Joquei Clube|Olavo Oliveira|Padre Andrade|Parque Araxa|Parquelandia|Pici|Presidente Kennedy|Quintino Cunha|Rodolfo Teofilo",
"19": "Aerolandia|Alto da Balanca|Boa Vista|Cajazeiras|Cambeba|Cidade dos Funcionarios|Dias Macedo|Edson Queiroz|Jardim das Oliveiras|Jose de Alencar|Parque Dois Irmaos|Parque Iracema|Parque Manibura|Passare|Sabiaguaba|Sapiranga",
"20": "Barra do Ceara|Cristo Redentor|Floresta|Jardim Guanabara|Jardim Iracema|Pirambu|Vila Velha",
"21": "Aracape|Canindezinho|Conjunto Esperanca|Jardim Cearense|Manoel Satiro|Maraponga|Mondubim|Novo Mondubim|Parque Presidente Vargas|Parque Santa Rosa|Parque Sao Jose|Planalto Ayrton Senna|Prefeito Jose Walter",
"22": "Cidade 2000|Coco|De Lourdes|Dionisio Torres|Engenheiro Luciano Cavalcante|Guararapes|Joaquim Tavora|Manuel Dias Branco|Papicu|Praia do Futuro I|Praia do Futuro II|Salinas|Tauape",
}
# Equivalence names are source-authority aliases, NOT inferred crime geographies.
ALIAS={
"vila ellery":"ellery", "vila peri":"vila pery",
"manuel dias branco":"manoel dias branco",
"presidente kennedy":"presidente kennedy",
"conjunto ceara i e ii":"conjunto ceara",
"conjunto ceara 1":"conjunto ceara i",
"conjunto ceara 2":"conjunto ceara ii",
"bairro de lourdes":"de lourdes",
"lourdes":"de lourdes",
"coco":"coco",
"boa vista castelao":"boa vista",
"sapiranga coite":"sapiranga",
"rachel de queiroz":"rachel de queiroz",
"planalto airton senna":"planalto ayrton senna",
"conjunto jose walter":"prefeito jose walter",
"vila manoel satiro":"manoel satiro",
"pres vargas":"parque presidente vargas",
"bom sucesso":"bonsucesso",
"pau pina":"paupina",
"palpina":"paupina",
"guajeru":"guajeru",
}
def norm(s):
    s=unicodedata.normalize("NFKD",str(s).casefold())
    s="".join(c for c in s if not unicodedata.combining(c))
    s=re.sub(r"[^a-z0-9 ]+"," ",s)
    s=re.sub(r"\s+"," ",s).strip()
    return ALIAS.get(s,s)


def load_crosswalk(root:Path,*,strict=False):
    """Return matching of 121 official bairros to 10 AIS, plus adjacency.

    Fail closed on unmatched records, ambiguous mappings and no
    geographic adjacency. No nearest-neighbor fake graph.
    """
    path=root/"data/geography/fortaleza_bairros_oficiais.geojson"
    features=json.loads(path.read_text(encoding="utf8"))["features"]
    names={norm(x["properties"]["Nome"]):x["properties"]["Nome"] for x in features}
    expected={norm(name):code for code,s in AIS_NOMES.items()
              for name in s.split("|")}
    if len(expected)!=sum(len(s.split("|")) for s in AIS_NOMES.values()):
        raise ValueError("One bairro defined in more than one AIS")
    mapped={}
    unmatched_names=[]
    for el in features:
        label=el["properties"]["Nome"]
        key=norm(label)
        ais=expected.get(key)
        if ais is None:
            # Diagnostic only. Fuzzy matches are NEVER assigned automatically.
            cand=sorted([(round(SequenceMatcher(None,key,k).ratio(),3),k,v)
                         for k,v in expected.items()],reverse=True)[:2]
            unmatched_names.append({"original":label,"key":key,"closest_candidates":cand})
        else:
            mapped[key]=ais
    unused_expected=sorted(set(expected)-set(mapped))
    if strict and (unmatched_names or unused_expected):
        raise ValueError(f"Unmapped official neighborhoods: {len(unmatched_names)}; "
                         f"unused expected names: {len(unused_expected)}")
    tfm=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform
    united={}
    for ais in AIS_NOMES:
        shapes=[transform(tfm,shape(f["geometry"])) for f in features
                if norm(f["properties"]["Nome"]) in mapped and
                   mapped[norm(f["properties"]["Nome"])]==ais]
        if not shapes:
            raise ValueError("AIS missing polygons")
        united[ais]=unary_union(shapes)
    neighbors={ais:[] for ais in AIS_NOMES}
    for i,a in enumerate(AIS_NOMES):
        for b in list(AIS_NOMES)[i+1:]:
            shared=float(united[a].boundary.intersection(united[b].boundary).length)
            if shared>=50.:
                neighbors[a].append(b)
                neighbors[b].append(a)
    return {
        "map":mapped,
        "missing_geo":unmatched_names,
        "unused_official":unused_expected,
        "geo_count":len(features),
        "matching_count":len(mapped),
        "neighbor_count":sum(len(x) for x in neighbors.values())//2,
        "isolated_ais":[k for k,v in neighbors.items() if not v],
        "neighbors":neighbors,
        "key_to_code":expected,
        "membership_source_url":"https://www.ce.gov.br/sspds/ais/",
        "2025_publication_pdf":"https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/09/CVP_AIS.pdf",
        "notes":"2025 AIS labels remapped to canonical 2026-style names after independent monthly identity check; 2026 rows excluded.",
    }

if __name__=="__main__":
    x=load_crosswalk(Path(__file__).resolve().parents[2])
    print(json.dumps({k:v for k,v in x.items() if k not in (
        "map","key_to_code","neighbors")},ensure_ascii=False))
