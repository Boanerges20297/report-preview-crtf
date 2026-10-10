"""R6.12 documentary 2023 AIS roster vs post-2026 list and fixed geo.

Manual roster transcribed from a CONTEMPORANEOUS 2023 SSPDS CVLI AIS
public PDF, not from model/CVLI counts or by subtracting new territory.
The 2019/2022 IPLANFOR geojson is only ONE COMMON REFERENCE SHAPE,
NOT an official 2023/2026 dated AIS boundary file. No claim of legal
territorial equivalence or official period-specific polygon crosswalk.

Omissions in 2023 summary can be disproved as relocations by
contemporaneous dated official narrative sources for some bairros,
but not all. 2026 list leaves Praia de Iracema out, yet a 2026
official article explicitly calls it AIS 08. Treat as uncertainty,
not a proven physical boundary change.
"""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import numpy as np
from shapely.geometry import shape
from shapely.ops import transform,unary_union
from pyproj import Transformer

from .cvp_historical_crosswalk import AIS_NOMES,norm
from .ais_version_audit import LEGACY_TO_2026

# 2023 roster TEXT as printed in 2023 SSPDS CVLI_AIS. This is a
# TRANSCRIPTION, NOT automated digitization of an authoritative GIS file.
# Combined I/II bairros are separated only because the published text
# explicitly said "I e II".
ROSTER_2023_LEGACY={
"1":"Cais do Porto|Vicente Pinzon|Mucuripe|Aldeota|Varjota|Praia de Iracema|Meireles",
"2":"Conjunto Ceara I|Conjunto Ceara II|Genibau|Granja Portugal|Bom Jardim|Granja Lisboa|Siqueira",
"3":"Messejana|Ancuri|Pedras|Barroso|Jangurussu|Conjunto Palmeiras|Curio|Lagoa Redonda|Guajeru|Sao Bento|Paupina|Parque Santa Maria|Coacu",
"4":"Centro|Moura Brasil|Carlito Pamplona|Alvaro Weyne|Vila Ellery|Monte Castelo|Farias Brito|Sao Gerardo|Jacarecanga",
"5":"Parangaba|Vila Pery|Itaoca|Itaperi|Dende|Pan Americano|Jardim America|Benfica|Democrito Rocha|Couto Fernandes|Montese|Damas|Bom Futuro|Vila Uniao|Jose Bonifacio|Parreao|Fatima|Serrinha|Aeroporto",
"6":"Antonio Bezerra|Quintino Cunha|Olavo Oliveira|Padre Andrade|Bela Vista|Pres Kennedy|Parquelandia|Amadeu Furtado|Parque Araxa|Rodolfo Teofilo|Bom Sucesso|Joao XXIII|Joquei Clube|Henrique Jorge|Autran Nunes|Pici|Dom Lustosa",
"7":"Edson Queiroz|Sabiaguaba|Cambeba|Jose de Alencar|Parque Iracema|Parque Manibura|Sapiranga|Cidade Funcionarios|Cajazeiras|Alto da Balanca|Aerolandia|Boa Vista|Dias Macedo|Parque Dois Irmaos|Passare",
"8":"Barra do Ceara|Vila Velha|Jardim Guanabara|Cristo Redentor|Pirambu|Floresta|Jardim Iracema",
"9":"Conjunto Esperanca|Canindezinho|Vila Manoel Satiro|Pres Vargas|Parque Sao Jose|Maraponga|Jardim Cearense|Parque Santa Rosa|Mondubim|Planalto Airton Sena|Conjunto Jose Walter",
"10":"Papicu|Lourdes|Cidade 2000|Praia do Futuro I|Praia do Futuro II|Manoel Dias Branco|Guararapes|Engenheiro Luciano Cavalcante|Sao Joao do Tauape|Salinas|Joaquim Tavora|Dionisio Torres",
}

PUBLICATION_2023_CVLI="https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2023/11/CVLI_AIS.pdf"
PUBLICATION_2023_CVP="https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2023/11/CVP_AIS.pdf"
PUBLICATION_2025_FIC="https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2026/02/Relatorio-Geral-de-Avaliacao-FIC-2025.pdf"
PUBLICATION_2026_NORMATIVE="https://www.supesp.ce.gov.br/wp-content/uploads/sites/89/2026/03/PORTARIA-NORMATIVA-N_-034_2026-%E2%80%93-GS_SSPDS.pdf"
PUBLICATION_CURRENT="https://www.ce.gov.br/sspds/ais/"

# Norm() already has many 2026 aliases but 2023 text includes more
# statutory short forms. These mappings affect NAME NORMALIZATION ONLY.
NAMES_2023_TO_IPLANFOR={
    "dende":"rachel de queiroz",       # Legally renamed in 2023
    "cidade funcionarios":"cidade dos funcionarios",
    "sao joao do tauape":"tauape",
    "pan americano":"panamericano",
    "pres kennedy":"presidente kennedy",
    "conjunto jose walter":"prefeito jose walter",
    "planalto airton sena":"planalto ayrton senna",
    "vila manoel satiro":"manoel satiro",
    "bom sucesso":"bonsucesso",
    "lourdes":"de lourdes",
    "vila ellery":"ellery",
}

# For these missing-from-summary entries, dated official press reports
# demonstrate a 2023 geographical affiliation, but do NOT substitute
# complete official GIS polygon versions.
OFFICIAL_CONTEMPORANEOUS_CORROBORATION={
    "coco":{
      "legacy_AIS":"10",
      "date":"2023-08-11",
      "url":"https://www.sspds.ce.gov.br/2023/08/11/cbmce-resgata-jiboia-que-estava-em-telhado-de-escola-no-bairro-coco/",
    },
    "jardim das oliveiras":{
      "legacy_AIS":"7",
      "date":"2023-02-14",
      "url":"https://www.ce.gov.br/sspds/2023/02/14/estudante-de-medicina-veterinaria-e-preso-em-flagrante-em-posse-de-animais-silvestres-em-fortaleza/",
    },
    "aracape":{
      "legacy_AIS":"9",
      "date":"2023-06-15",
      "url":"https://www.ce.gov.br/2023/06/15/chefe-de-grupo-criminoso-investigado-por-homicidios-e-preso-pela-policia-civil-em-pentecoste/",
    },
}
# 2023 press independently confirms the name Novo Mondubim existed
# but DOES NOT explicitly specify its 2023 AIS in identified source.
NOVO_MONDUBIM_NOT_AIS_VERIFIED_2023={
    "date":"2023-01-19",
    "url":"https://www.ce.gov.br/2023/01/19/policia-civil-apreende-animais-exoticos-oriundos-da-australia-e-da-asia-em-cativeiro-em-fortaleza/",
    "proof":"2023 name existence only, no explicit AIS 9 label",
}

def canonical_2023(s):
    key=norm(s)
    return NAMES_2023_TO_IPLANFOR.get(key,key)

def roster_from_words(groups,*,normalize=canonical_2023):
    result={}
    duplicates=[]
    for area,names in groups.items():
        for element in names.split("|"):
            key=normalize(element)
            if key in result:duplicates.append((key,result[key],area))
            result[key]=area
    if duplicates:
        raise ValueError(f"Bairros duplicated across AIS: {duplicates}")
    return result


def compare_to_2026(root:Path,*,save_shapes=False):
    features=json.loads((root/"data/geography/fortaleza_bairros_oficiais.geojson")
                        .read_text(encoding="utf8"))["features"]
    if len(features)!=121:raise ValueError("IPLANFOR geometry changed")
    alias_geo={norm(f["properties"]["Nome"]):f for f in features}
    old=roster_from_words(ROSTER_2023_LEGACY)
    # The 2026 Portaria / official SSPDS list omitted Praia de Iracema
    # from AIS08; 2026 news still describes it as AIS08.
    list2026={
        a:"|".join(v for v in names.split("|") if not (
            a=="08" and norm(v)==norm("Praia de Iracema")))
        for a,names in AIS_NOMES.items()
    }
    newer=roster_from_words(list2026,normalize=norm)
    if len(alias_geo)!=121:
        raise ValueError("Geometry has duplicate names")
    if set(old)-set(alias_geo) or set(newer)-set(alias_geo):
        raise ValueError({"old_unknown":sorted(set(old)-set(alias_geo)),
                          "new_unknown":sorted(set(newer)-set(alias_geo))})
    absent_old=sorted(set(alias_geo)-set(old))
    absent_new=sorted(set(alias_geo)-set(newer))
    matches={
        k:(old[k],newer[k])
        for k in set(old)&set(newer)
    }
    overlap_nominal=defaultdict(int)
    for a,b in matches.values():
        overlap_nominal[(a,b)]+=1
    inconsistent=[
      (b,a0,a1) for b,(a0,a1) in matches.items()
      if LEGACY_TO_2026.get(a0)!=a1
    ]
    # PROJECTION onto a SINGLE 2019/2022 IPLANFOR reference, no actual
    # older and newer AIS polygon layer.
    projection=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform
    area={key:float(transform(projection,shape(f["geometry"])).area)/1e6
          for key,f in alias_geo.items()}
    city_area=sum(area.values())
    matched_km2=sum(area[k] for k in matches)
    missing_km2_old=sum(area[k] for k in absent_old)
    missing_km2_new=sum(area[k] for k in absent_new)
    # Do NOT store a full map with polygons as an "official AIS" overlay.
    result={
      "schema":"crtf-r612-archived-roster-2019-reference-coverage-v1",
      "source_2023":[PUBLICATION_2023_CVLI,PUBLICATION_2023_CVP],
      "source_2026":[PUBLICATION_2026_NORMATIVE,PUBLICATION_CURRENT],
      "2023_list_transcription":"MANUALLY_PREPARED_FROM_PUBLISHED_SSPDS_DOCUMENT",
      "projected_geometry":"IPLANFOR reference 121 neighborhoods, 2019/2022; NOT dated AIS polygons",
      "source_2023_listed_bairros":len(old),
      "source_2026_listed_bairros":len(newer),
      "reference_bairros":len(alias_geo),
      "2023_not_listed":absent_old,
      "2026_not_listed":absent_new,
      "2023_missing_from_summary_with_2023_official_AIS_corroboration":{
          k:OFFICIAL_CONTEMPORANEOUS_CORROBORATION[k]
          for k in absent_old if k in OFFICIAL_CONTEMPORANEOUS_CORROBORATION},
      "2023_missing_from_summary_unverified_AIS":{
          k: NOVO_MONDUBIM_NOT_AIS_VERIFIED_2023 if k=="novo mondubim"
          else {"reason":"No contemporaneous source with explicit AIS"}
          for k in absent_old if k not in OFFICIAL_CONTEMPORANEOUS_CORROBORATION},
      "2025_retrospective_full_roster_source":PUBLICATION_2025_FIC,
      "same_code_permutation_disagreements_among_listed_bairros":[
          {"bairro":b,"legacy_AIS":a0,"2026_AIS":a1}
          for b,a0,a1 in inconsistent],
      "common_listed_bairros":len(matches),
      "common_listed_projection_km2":round(matched_km2,5),
      "2019_reference_city_bairros_area_km2":round(city_area,5),
      "reference_coverage_common_listed_fraction":round(matched_km2/city_area,6),
      "2023_list_omission_area_km2":round(missing_km2_old,5),
      "2026_list_omission_area_km2":round(missing_km2_new,5),
      "caution":"These area measures are coverage of WORD LISTS projected on common neighborhood polygons, NOT a certified historical crosswalk or legal AIS area change.",
      "2026_Praia_de_Iracema_missing_list_but_2026_official_context":{
          "dated_official_article":"https://www.ce.gov.br/2026/05/15/suspeito-de-trafico-de-drogas-e-capturado-pela-pmce-na-praia-de-iracema/",
          "claimed_AIS":"08","treat_as":"2026_DOCUMENT_TEXT_DISCREPANCY",
      },
      "2023_has_confirmatory_dated_geopolygons":False,
      "2026_has_confirmatory_dated_geopolygons":False,
      "cvp_cannot_be_reassigned_to_old_or_new_bairro_with_aggregate_only":True,
      "full_historical_ais_geometric_crosswalk_ready":False,
      "area_identity_certified":False,
    }
    if len(absent_old)!=4 or len(absent_new)!=1 or inconsistent:
        raise AssertionError({"old_missing":absent_old,
                              "new_missing":absent_new,
                              "inconsistent":inconsistent})
    return result
