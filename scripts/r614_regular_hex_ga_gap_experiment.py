"""R6.14 — original regular hex colmeia GA and historical lookback ablation.

Single exploratory pre-2025 controlled experiment:
- design cutoffs: Dec 1, 2024 (fit), Dec 1-31 2024 (COMMON test).
- prefit historical windows: 90,180,365,540d, each end Nov 30.
- each GA individual g=(dx,dy,theta,R) is ORIGINAL hex-generator.
- temporal fitness uses ONLY Nov 3-30 2024 (same optimization
  validation window for all lookbacks); fitting ends Nov 2.
- holdout Dec 2024 is not seen by GA and is identical for all arms.
- metric is event-level SPATIAL DENSITY log score, normalized by
  cell area against city-uniform density. No within-hex forecast
  targets may be claimed comparable merely on counts (MAUP).
- fixed regular hex control, 2 seeds, 6 individuals, 5 generations.
- NO 2025/26/27 data used. This is NOT a fresh blind test (2024 was
  previously examined in other CRTF research), NO operational ranking.
"""
from __future__ import annotations
import json,sys,math
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer

ROOT=Path(__file__).resolve().parents[1]
LEGACY=ROOT.parent/"crime-predict_mosaico"/"src"
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(LEGACY))
from grid_generator import HexagonalGrid
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.config import ARTEConfig
from src.crtf.boundary import load_fortaleza_boundary

SOURCE=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/r614_hex_colmeia_gap_ga_comparison.json"
TRAIN_END=pd.Timestamp("2024-12-01")
REPORT_END=pd.Timestamp("2025-01-01")
FIT_VALIDATION_DAYS=28
GAPS=(90,180,365,540)
SEEDS=(7,19)
TARGET_HEX=35
MAX_DIFF=5
PSEUDO_CITY_COUNT=35.
GA_POP=6
GA_GENERATIONS=5
R_MIN=.019
R_MAX=.030
FITNESS_REQUIRED_COVERAGE=.995

def get_source():
    cvli=ARTEOperationalTrainer(ARTEConfig()).load_events_csv(SOURCE)
    cvli=cvli.loc[(cvli.event_time>=pd.Timestamp("2023-01-01"))&
                  (cvli.event_time<REPORT_END)].copy()
    if len(cvli)<1200 or cvli.event_time.max()>=REPORT_END:
        raise ValueError("Unexpected source verification fence")
    boundary=shape(load_fortaleza_boundary())
    if not boundary.is_valid:raise ValueError("Official boundary invalid")
    bbox=boundary.bounds
    return cvli,boundary,bbox

def subset(events,start,end):
    return events.loc[(events.event_time>=start)&
                      (events.event_time<end)].copy()

def grid_of(g,boundary,bbox):
    return HexagonalGrid(bbox,dx=float(g[0]),dy=float(g[1]),
                         theta=float(g[2]),R=float(g[3]),
                         study_area=boundary)

def assigned(frame,grid):
    return grid.assign_points(frame.rename(
        columns={"lon":"longitude","lat":"latitude"}))

def build_cell_areas(grid,projection):
    # EPSG:31984 area, even for MultiPolygons clipped against municipality.
    areas=np.array([transform(projection,polygon).area/1.e6
                    for polygon in grid.display_hexagons],dtype=float)
    if (areas<=0).any() or not np.isfinite(areas).all():
        raise ValueError("Invalid clipped cell area")
    return areas

def spatial_score(train,eval_frame,grid,project):
    if len(train)<60 or len(eval_frame)<10:
        return None
    i_train=assigned(train,grid)
    i_test=assigned(eval_frame,grid)
    if (i_train<0).any() or (i_test<0).any():
        return None
    areas=build_cell_areas(grid,project)
    reference_area=transform(project,grid.study_area).area/1.e6
    fraction=float(areas.sum()/reference_area)
    if not (.995<=fraction<=1.001):
        return None  # No phantom gains from missing municipal polygons.
    N=len(grid.display_hexagons)
    if i_train.max()>=N or i_test.max()>=N:
        raise ValueError("Outside tessellation array")
    weights=areas/areas.sum()
    observed=np.bincount(i_train,minlength=N).astype(float)
    future_counts=np.bincount(i_test,minlength=N).astype(float)
    probs=(observed+PSEUDO_CITY_COUNT*weights)/(len(i_train)+PSEUDO_CITY_COUNT)
    predicted_logratio=np.log(probs/weights)
    return {
        "mean_log_density_lift_over_city_uniform":float(np.sum(
            future_counts*predicted_logratio)/len(i_test)),
        "hex_count":N,
        "city_polygon_coverage_fraction":round(fraction,6),
        "empty_train_cells":int((observed==0).sum()),
        "active_train_cells":int((observed>0).sum()),
        "test_events":len(i_test),
        "train_events":len(i_train),
    }

def fixed_config():
    # Geometry-only, not tuned on future event counts:
    return np.array([0.,0.,0.,.023],dtype=float)

BOUNDS=np.array([[0.,1.],[0.,1.],[0.,np.pi/3],[R_MIN,R_MAX]])
def candidate_key(g):
    return tuple(np.round(g,9).tolist())

def evolve(*,past,inner,boundary,bbox,project,seed):
    rng=np.random.default_rng(seed)
    cache={}
    def assess(g):
        key=candidate_key(g)
        if key not in cache:
            grid=grid_of(g,boundary,bbox)
            N=len(grid.display_hexagons)
            # Fail closed: exactly comparable approximate effective K35
            if abs(N-TARGET_HEX)>MAX_DIFF:
                cache[key]=(-10.,{"hex_count":N,"reason":"K_NOT_WITHIN_30_TO_40"})
            else:
                score=spatial_score(past,inner,grid,project)
                if score is None:
                    cache[key]=(-10.,{"hex_count":N,"reason":"GEOGRAPHIC_COVERAGE_OR_SUPPORT"})
                else:
                    penalty=.02*abs(N-TARGET_HEX)
                    cache[key]=(score["mean_log_density_lift_over_city_uniform"]-penalty,
                                {**score,"penalty":penalty})
        return cache[key]
    population=[fixed_config()]
    while len(population)<GA_POP:
        population.append(rng.uniform(BOUNDS[:,0],BOUNDS[:,1]))
    champion=None
    champion_value=(-float("inf"),{})
    for generation in range(GA_GENERATIONS):
        ranked=sorted([(assess(x)[0],x.copy()) for x in population],
                      key=lambda pair:pair[0],reverse=True)
        if ranked[0][0]>champion_value[0]:
            champion_value=(ranked[0][0],assess(ranked[0][1])[1])
            champion=ranked[0][1].copy()
        # Elite + tournament; arithmetic crossover, Gaussian mutation
        pool=[x for value,x in ranked[:max(3,GA_POP//2)]]
        new_pop=[x.copy() for value,x in ranked[:2]]
        while len(new_pop)<GA_POP:
            x,y=rng.choice(len(pool),size=2,replace=True)
            ratio=float(rng.uniform(.1,.9))
            child=ratio*pool[x]+(1-ratio)*pool[y]
            for index in range(len(child)):
                if rng.random()<.3:
                    child[index]+=rng.normal(0,.08*(1-generation/GA_GENERATIONS))*(
                        BOUNDS[index,1]-BOUNDS[index,0])
            new_pop.append(np.clip(child,BOUNDS[:,0],BOUNDS[:,1]))
        population=new_pop
    if champion is None or champion_value[0]<=-9:
        return {"accepted":False,"reason":"NO_K35_GEOMETRY_WITH_COVERAGE",
                "evaluations":len(cache),"seed":seed}
    return {"accepted":True,
            "g":[round(float(x),8) for x in champion],
            "inner_objective":round(champion_value[0],6),
            "inner_score":champion_value[1],
            "seed":seed,"evaluations":len(cache)}

def run(*,save=True):
    events,boundary,bbox=get_source()
    projection=Transformer.from_crs("EPSG:4326","EPSG:31984",
                                    always_xy=True).transform
    outer=subset(events,TRAIN_END,REPORT_END)
    inner_start=TRAIN_END-pd.Timedelta(days=FIT_VALIDATION_DAYS)
    inner=subset(events,inner_start,TRAIN_END)
    if len(outer)<25 or len(inner)<25:
        raise ValueError("Not enough inner/outer observations")
    arms=[]
    for gap in GAPS:
        start=TRAIN_END-pd.Timedelta(days=gap)
        training=subset(events,start,inner_start)
        if len(training)<80:raise ValueError(f"Data too sparse at {gap}d")
        fixed=spatial_score(training,outer,
              grid_of(fixed_config(),boundary,bbox),projection)
        configs=[]
        for seed in SEEDS:
            result=evolve(past=training,inner=inner,boundary=boundary,
                          bbox=bbox,project=projection,
                          seed=seed)
            if result["accepted"]:
                spatial=spatial_score(training,outer,
                          grid_of(result["g"],boundary,bbox),projection)
                result["common_dec_2024_score"]=spatial
            configs.append(result)
        arms.append({
            "gap_days":gap,
            "train_start":str(start.date()),
            "fit_end_exclusive":str(inner_start.date()),
            "inner_optimization_validation_start":str(inner_start.date()),
            "internal_validation_end_exclusive":str(TRAIN_END.date()),
            "outer_common_holdout_start":str(TRAIN_END.date()),
            "outer_common_holdout_end_exclusive":str(REPORT_END.date()),
            "fit_event_count":len(training),
            "inner_event_count":len(inner),
            "outer_event_count":len(outer),
            "fixed_hex_baseline_common_holdout":fixed,
            "GA_runs":configs
        })
    summary={
       "schema":"crtf-r614-regular-hex-GA-gap-exploratory-2024-v1",
       "status":"INTERNAL_BACKTEST_PREVIOUSLY_EXPLORED_YEAR_NOT_BLIND",
       "provenance":sha256(SOURCE.read_bytes()).hexdigest(),
       "legacy_grid_sha256":sha256((LEGACY/"grid_generator.py").read_bytes()).hexdigest(),
       "origin":"Original regular hexagonal colmeia g=(dx,dy,theta,R); NOT Voronoi ARTE/GA35",
       "geometry_boundary":"official municipal IBGE Fortaleza",
       "training_year_data":["2023","2024"],
       "test_month":"2024-12",
       "2025_2026_rows_in_source_filtered_out_before_fit_and_evaluation":True,
       "2027_blind_holdout_unread":True,
       "prior_settings":{
           "target_hex_count":TARGET_HEX,"allowed_plus_minus":MAX_DIFF,
           "g_radius_bounds_in_degrees":[R_MIN,R_MAX],
           "internal_validation_last_days":FIT_VALIDATION_DAYS,
           "GA_population":GA_POP,"GA_generations":GA_GENERATIONS,
           "GA_seeds":list(SEEDS),
           "shrinkage_pseudocount_city":PSEUDO_CITY_COUNT,
           "gaps_days":list(GAPS),
           "metric":"per-incident spatial point density log-lift vs city-uniform, area normalized"
       },
       "limitations":[
           "Both internal validation and December 2024 belong to year already explored in prior CRTF experiments; NOT a confirmatory test.",
           "This geometry-focused GA differs from original GA objective based on weekly prediction MSE, which is not valid under short lookbacks with hardcoded 2025 split.",
           "One December 2024 common evaluation period, not enough to select an operationally valid historical gap.",
           "R angular degree unit and clipped hex count differ from K target; enforce K=35+/-5 and no lost observations.",
           "Not CVLI probability calibration; no future classification or prediction of event total; exploratory spatial density only.",
           "No CVP, no AIS, no risk/ranking released; staging file contains 2025/26 records but they are filtered before model selection/evaluation; separate blind 2027 holdout never accessed."],
       "arms":arms,
       "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
    return summary

if __name__=="__main__":
    q=run()
    print(json.dumps([{"gap":a["gap_days"],
                       "train":a["fit_event_count"],
                       "baseline":None if a["fixed_hex_baseline_common_holdout"] is None else
                         a["fixed_hex_baseline_common_holdout"]["mean_log_density_lift_over_city_uniform"],
                       "genetic_runs":[{"seed":b["seed"],"ok":b["accepted"],
                          "hex":b.get("inner_score",{}).get("hex_count"),
                          "dec_test_lift":(b.get("common_dec_2024_score") or {}).get(
                                    "mean_log_density_lift_over_city_uniform")}
                                 for b in a["GA_runs"]]}
                     for a in q["arms"]],ensure_ascii=False))
