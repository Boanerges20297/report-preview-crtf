"""R6.9 isolate incremental information added by LOCAL or TRUE NEIGHBOR CVP.

Compute paired, block-month bootstrap of out-of-sample Poisson deviance
difference between adjacent nested models. Same train/test, no
parameter or graph selection based on 2025. Also compare 2024 and 2025.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r69_cvp_neighbor_incremental_benchmark import (
    matrix_from_sources,build_design,single_fit,LEVELS)
OUT=ROOT/"data/runtime/research/r69_direct_local_neighbor_incremental.json"
B=2000
RNG=690451

def deviance_contributions(y,z):
    yy=np.asarray(y,dtype=float)
    zz=np.clip(np.asarray(z,dtype=float),1e-12,None)
    term=np.zeros_like(yy,dtype=float)
    np.multiply(yy,np.log(np.maximum(yy,1e-12)/zz),out=term,where=yy>0)
    return 2*(term-(yy-zz))

def compare(*,save=True):
    cvli,cvp,w,integrity=matrix_from_sources()
    X,y,meta,cutoffs,labels=build_design(cvli,cvp,w)
    rng=np.random.default_rng(RNG)
    result={}
    for year in (2024,2025):
        train=(meta.year<year).to_numpy()
        test=(meta.year==year).to_numpy()
        pred={name:single_fit(matrix,y,train,test) for name,matrix in X.items()}
        loss={name:deviance_contributions(y[test],p) for name,p in pred.items()}
        months=np.asarray(meta[test].month)
        unique=sorted(set(months))
        combos=(
            (LEVELS[0],LEVELS[1],"municipal_cvp_added"),
            (LEVELS[1],LEVELS[2],"local_cvp_after_municipal"),
            (LEVELS[2],LEVELS[3],"real_neighbors_after_local"),
            (LEVELS[0],LEVELS[3],"full_cvp_vs_cvli_only"),
        )
        rows={}
        for a,b,key in combos:
            gain=loss[a]-loss[b]
            bymonth=np.array([float(gain[months==m].mean()) for m in unique])
            vals=[]
            for _ in range(B):
                starts=rng.integers(0,len(unique),size=int(np.ceil(len(unique)/3)))
                ind=np.concatenate([np.arange(k,k+3)%len(unique) for k in starts])[:len(unique)]
                vals.append(float(bymonth[ind].mean()))
            rows[key]={
                "paired_deviance_gain_per_area_month":round(float(gain.mean()),6),
                "exploratory_95pct_block_interval":[round(float(np.quantile(vals,z)),6)
                                                     for z in (.025,.975)]
            }
        result[str(year)]=rows
    out={
      "schema":"crtf-r69-isolate-neighbor-and-local-cvp-increment-v1",
      "comparison":"Full sequence of models, each compared only to its immediate nested predecessor",
      "units":"Improvement in mean out-of-sample Poisson deviance per territory-month; positive is better",
      "training_timeline":"2023->2024 and 2023-24->2025",
      "block_months":3,"bootstrap_repetitions":B,
      "paired_results":result,
      "limitations":["Both calendar years retrospective; 2025 reused elsewhere; results are exploratory.",
       "Bootstrap by monthly blocks on predicted residuals only, not refitted, may understate uncertainty.",
       "No independent real regime labels or causal experiment.",
       "No area-level risk list, coordinates or operational rankings."],
      "deployment_allowed":False
    }
    if save:
        OUT.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf8")
    return out
if __name__=="__main__":
    x=compare()
    print(json.dumps(x["paired_results"],ensure_ascii=False))
