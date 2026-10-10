"""R5.4: real territorial shape/topology equivalence audit, training only.

Exact polygon intersections are measured on SIRGAS-2000 / UTM 24S;
marginally matched regions can differ radically in spatial footprint.
No future event scores or new control selection; replay the frozen R5.2
control generator and compare spatial ONLY 2022-24 candidate geometry.
Do NOT interpret regional overlap as movement of crime or factions.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from pyproj import Transformer
from scipy.optimize import linear_sum_assignment
from shapely.geometry import shape
from shapely.ops import transform, unary_union

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r4_2022_candidate_placebos import SEEDS,load_research_cohort
from scripts.r52_support_comum import (
    audit_seed,historical_only,OUTPUT as R52_PATH)
from scripts.r53_avaliar_controles_elegiveis import (
    check_training_audit_against_r52)
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/r54_topology_area_overlap.json"
PROJECT=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform
MIN_SHARED_BORDER_KM=.05
FOOTPRINT_TOLERANCE=1e-5


def region_polygons(geometry):
    features=geometry.geojson.get("features",[])
    if len(features)!=geometry.k:
        raise ValueError("Invalid geometry region count")
    return [shape(feature["geometry"]) for feature in features]


def topology_from_polygons(base,control, *, common_boundary_tolerance=FOOTPRINT_TOLERANCE,
                           min_shared_border_km=MIN_SHARED_BORDER_KM):
    """Permutation-invariant *actual polygon* matching and neighbor overlap.

    Assignment maximizes sum of real intersecting polygon area, not centroid
    proximity or historical event counts. Region IDs have no temporal meaning.
    """
    if len(base)!=len(control) or len(base)<2:
        raise ValueError("Both partitions must contain same K>=2 polygons")
    a=[transform(PROJECT,p) for p in base]
    b=[transform(PROJECT,p) for p in control]
    if any(p.is_empty or not p.is_valid or p.area<=0 for p in a+b):
        raise ValueError("All regions must be valid positive-area polygons")
    footprint_a=unary_union(a)
    footprint_b=unary_union(b)
    union=footprint_a.union(footprint_b).area
    if union<=0:
        raise ValueError("Empty spatial footprint")
    mismatch=footprint_a.symmetric_difference(footprint_b).area/union
    if mismatch>common_boundary_tolerance:
        raise ValueError("Different municipal footprints, cannot compare")
    sum_a=sum(p.area for p in a)
    sum_b=sum(p.area for p in b)
    if abs(sum_a/footprint_a.area-1)>1e-5 or abs(sum_b/footprint_b.area-1)>1e-5:
        raise ValueError("Regions overlap or leave unrepresented internal area")
    n=len(a)
    intersections=np.zeros((n,n),dtype=float)
    for i,p in enumerate(a):
        for j,q in enumerate(b):
            intersections[i,j]=p.intersection(q).area
    row,col=linear_sum_assignment(-intersections)
    order=np.empty(n,dtype=int)
    order[row]=col
    pair_intersections=intersections[np.arange(n),order]
    numerator=float(pair_intersections.sum())
    agreement=numerator/float(footprint_a.area)
    ious=np.array([
        pair_intersections[i]/(a[i].area+b[order[i]].area-pair_intersections[i])
        for i in range(n)])
    region_areas=np.array([p.area for p in a])
    # Compare adjacency only after spatial label alignment. Border length
    # on the true projected polygons; exclude point-only touching and slivers.
    shared_min=min_shared_border_km*1000.
    def links(polygons):
        pairs=set()
        for i in range(n):
            for j in range(i+1,n):
                edge=polygons[i].boundary.intersection(polygons[j].boundary)
                if edge.length>=shared_min:
                    pairs.add((i,j))
        return pairs
    links_a=links(a)
    aligned=[b[order[i]] for i in range(n)]
    links_b=links(aligned)
    union_links=links_a|links_b
    edge_jaccard=(len(links_a&links_b)/len(union_links)) if union_links else 1.
    return {
        "matched_area_fraction":round(float(agreement),6),
        "median_matched_region_iou":round(float(np.median(ious)),6),
        "area_weighted_matched_iou":round(float(np.average(ious,weights=region_areas)),6),
        "regions_iou_at_least_half":int(np.sum(ious>=.5)),
        "adjacency_jaccard":round(float(edge_jaccard),6),
        "adjacency_edges_reference":len(links_a),
        "adjacency_edges_control":len(links_b),
        "common_edges":len(links_a&links_b),
        "different_footprint_area_fraction":round(float(mismatch),9),
        "municipal_area_km2":round(float(footprint_a.area)/1e6,6),
        "shared_border_cutoff_km":min_shared_border_km,
        "matching":"maximizing true intersected polygon area in EPSG:31984, no region-ID semantics",
    }


def topology_of_geometries(base,control):
    return topology_from_polygons(region_polygons(base),region_polygons(control))


def audit(*,seeds=SEEDS,iterations=500,variants=2,top=4,moves=32,save=False):
    if not R52_PATH.is_file():
        raise FileNotFoundError("R5.2 frozen train-only audit missing")
    frozen=json.loads(R52_PATH.read_text(encoding="utf8"))
    expected={
        "iterations_sa":iterations,
        "raw_variants_per_weighted_mode":variants,
        "optimization_starts_per_seed":top,
        "optimization_moves_per_start":moves}
    for k,v in expected.items():
        if frozen["settings"][k]!=v:
            raise ValueError("R5.2 parameters differ: "+k)
    events,provenance=load_research_cohort()
    if frozen["source_provenance"]!=json.loads(json.dumps(provenance)):
        raise ValueError("R5.2 source fingerprints differ")
    dev=historical_only(events.loc[events.year.between(2022,2024)].copy())
    boundary=load_fortaleza_boundary()
    rows=[]
    for seed in seeds:
        sample=audit_seed(dev,boundary,seed=int(seed),
                          iterations=iterations,raw_variants=variants,
                          top_starts=top,moves=moves,return_geometries=True)
        clean={k:v for k,v in sample.items() if not k.startswith("_")}
        check_training_audit_against_r52(frozen,int(seed),clean)
        base=sample["_arte_geometry"]
        families={}
        for kind,key in (("pure_spatial","_raw_eligible_geometries"),
                         ("conditioned_marginals","_conditioned_eligible_geometries")):
            candidates=sample[key]
            shape_reports=[
                {"generator":name,"topology":topology_of_geometries(base,geom)}
                for name,geom in candidates]
            families[kind]={
                "controls_eligible":len(candidates),
                "topology":shape_reports,
                "seed_sufficient_for_R53":len(candidates)>=2}
        rows.append({"seed":int(seed),"families":families})
        for kind,v in families.items():
            if v["topology"]:
                a=np.mean([x["topology"]["matched_area_fraction"] for x in v["topology"]])
                j=np.mean([x["topology"]["adjacency_jaccard"] for x in v["topology"]])
                print(f"SEED {seed} {kind}: n={v['controls_eligible']} polygon area agreement={a:.4f}, adjacency Jaccard={j:.4f}",flush=True)
            else:
                print(f"SEED {seed} {kind}: n=0; ABSTAIN",flush=True)
    response={
        "schema":"crtf-r54-topology-audit-v1",
        "status":"EXPLORATORY_GEOMETRY_ONLY_R52_FROZEN_REPLAY",
        "source_provenance":provenance,
        "params":{**expected,
                  "development_years":[2022,2023,2024],
                  "future_outcomes_used":False,
                  "projection":"EPSG:31984",
                  "shared_boundary_length_km_min":MIN_SHARED_BORDER_KM,
                  "matching_type":"Hungarian maximizing actual intersection area"},
        "results":rows,
        "summary":{
            "pure_eligible":sum(r["families"]["pure_spatial"]["controls_eligible"] for r in rows),
            "conditioned_eligible":sum(r["families"]["conditioned_marginals"]["controls_eligible"] for r in rows),
            "seed_count":len(rows)},
        "limitations":[
            "2022 candidate historical rows remain unverified at individual JSON level.",
            "R5.2 eligibility is conditioned on SA marginal distributions EVEN for pure spatial generator.",
            "Conditioned controls are optimized against SA training marginals; not independent of all SA outputs.",
            "Shape/adjacency differences cannot be interpreted as observed crime movement.",
            "Post-hoc spatial diagnostics cannot become evaluation-time tuned gates.",
            "No CVLI future probabilities, AUC, Brier, screenshot, database updates, releases or push."],
        "publication_allowed":False}
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(response,ensure_ascii=False,indent=2),encoding="utf8")
    return response


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--seeds",type=int,nargs="+",default=list(SEEDS))
    ap.add_argument("--iterations",type=int,default=500)
    ap.add_argument("--variants",type=int,default=2)
    ap.add_argument("--top",type=int,default=4)
    ap.add_argument("--moves",type=int,default=32)
    ap.add_argument("--save-research",action="store_true")
    x=ap.parse_args()
    y=audit(seeds=x.seeds,iterations=x.iterations,
            variants=x.variants,top=x.top,moves=x.moves,save=x.save_research)
    print(json.dumps({"status":y["status"],"summary":y["summary"],"publication_allowed":False}))
