"""R6.20: no-tuning probability calibration & temporal stability audit of R6.19.

Re-runs ONLY the identical B0 and B1 RFs already pre-specified R6.19,
without fitting any calibrator and WITHOUT using 2026 outcomes in training.
Compares B0 to an honest constant PRE-2026 TRAIN prevalence baseline,
reports observed/expected counts, fixed-width 0.1/0.2/... reliability
bins, quarter and month stability, and month-block descriptive
uncertainty. One Brier skill score vs train-frequency naive reference.
Excludes any individual/geospatial scores/rankings from output.
Official 2026 comparison only aggregates separately via cited SSPDS
public press, never supplies features, labels or any inferred records.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
import json,sys
import numpy as np
from sklearn.metrics import average_precision_score,brier_score_loss,log_loss
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r619_belem_status_2025_2026_experiment import panel,rf_predict
OUT=ROOT/"data/runtime/research/r620_calibration_stability_2025_2026.json"
BIN_EDGES=(0.,.1,.2,.3,.4,.6,1.)
MONTHS=("2026-01","2026-02","2026-03","2026-04","2026-05",
        "2026-06","2026-07","2026-08","2026-09")
BLOCK_SEED=620
N_BOOT=2000

def as_float(x):
    return round(float(x),6)

def score(y,p):
    return {"n":int(len(y)),
            "observed_positive":int(np.sum(y)),
            "observed_positive_fraction":as_float(y.mean()),
            "mean_predicted_probability":as_float(p.mean()),
            "predicted_positive_sum_expected":as_float(p.sum()),
            "observed_minus_expected":as_float(y.sum()-p.sum()),
            "observed_to_expected":as_float(y.sum()/p.sum()) if p.sum()>0 else None,
            "brier":as_float(brier_score_loss(y,p)),
            "logloss":as_float(log_loss(y,p,labels=[0,1])),
            "AP_PR_AUC":as_float(average_precision_score(y,p))
                   if len(np.unique(y))==2 else None}

def reliability(y,p):
    result=[];ece=0.
    for j,(low,high) in enumerate(zip(BIN_EDGES[:-1],BIN_EDGES[1:])):
        select=(p>=low)&((p<high) if j<len(BIN_EDGES)-2 else p<=high)
        n=int(select.sum())
        if not n:
            result.append({"probability_bin":f"[{low:.1f},{high:.1f}{']' if j==len(BIN_EDGES)-2 else ')'}",
                           "n":0,"n_positive":0,"mean_prediction":None,"observed_rate":None})
            continue
        avg=float(p[select].mean())
        freq=float(y[select].mean())
        ece+=(n/len(y))*abs(avg-freq)
        result.append({
          "probability_bin":f"[{low:.1f},{high:.1f}{']' if j==len(BIN_EDGES)-2 else ')'}",
          "n":n,"n_positive":int(y[select].sum()),
          "mean_prediction":as_float(avg),
          "observed_rate":as_float(freq),
          "absolute_calibration_gap":as_float(abs(avg-freq)),
        })
    return {"fixed_bins":result,
           "ECE_fixed_bin_absolute_difference":as_float(ece),
           "NOTE":"Descriptive (6 coarse bins, some sparse), not out-of-sample recalibration"}

def month_diagnostics(y,p0,p1,pn,months):
    out=[]
    for s in MONTHS:
        mask=months==s
        if mask.sum()!=121:raise ValueError("Incomplete monthly support")
        a=score(y[mask],p0[mask])
        b=score(y[mask],p1[mask])
        c=score(y[mask],pn[mask])
        out.append({
           "month":s,"observed_positive_bairro_months":a["observed_positive"],
           "B0_predicted_prob_mean":a["mean_predicted_probability"],
           "B1_predicted_prob_mean":b["mean_predicted_probability"],
           "B0_brier":a["brier"],"B1_brier":b["brier"],
           "naive_brier":c["brier"],
           "B0_Brier_skill_vs_train_constant":
                     as_float(1.-a["brier"]/c["brier"]),
           "B0_AP":a["AP_PR_AUC"],
           "B1_AP":b["AP_PR_AUC"],
           "month_prevalence":a["observed_positive_fraction"],
        })
    return out

def sampled_bootstrap(y,p0,p1,pn,months):
    """3-month circular blocks resampled, all 121 areas kept per month."""
    rng=np.random.default_rng(BLOCK_SEED)
    ind=[np.flatnonzero(months==mon) for mon in MONTHS]
    if any(len(ix)!=121 for ix in ind):raise ValueError("Unexpected monthly count")
    diff=[]
    skill=[]
    pr_delta=[]
    for _ in range(N_BOOT):
        starts=rng.integers(0,len(MONTHS),size=3)
        chosen=np.concatenate([
           ind[int(i)%9] for st in starts for i in range(int(st),int(st)+3)])
        yt=y[chosen]
        a=p0[chosen]
        b=p1[chosen]
        c=pn[chosen]
        db=float(np.mean((b-yt)**2-(a-yt)**2))
        diff.append(db)
        skill.append(1-float(np.mean((a-yt)**2)/np.mean((c-yt)**2)))
        if len(np.unique(yt))==2:
            pr_delta.append(float(average_precision_score(yt,b)-
                                  average_precision_score(yt,a)))
    def ci(arr):
        return [as_float(v) for v in np.quantile(arr,[.025,.975])]
    return {
       "method":"paired circular blocks 3 adjacent months among nine; descriptive only",
       "resamples":N_BOOT,
       "B1_minus_B0_Brier_loss_95pct":ci(diff),
       "B0_Brier_skill_over_training_constant_95pct":ci(skill),
       "B1_minus_B0_PR_AUC_95pct":ci(pr_delta),
       "small_n_calendar_blocks":True,
       "does_not_certify_future_generalization":True,
    }

def run(*,save=True):
    (X0,X1),y,meta,ref=panel()
    train=(meta.year==2025).to_numpy()
    test=(meta.year==2026).to_numpy()
    if (train.sum(),test.sum())!=(1089,1089):
        raise ValueError("Temporal protocol mismatch")
    if meta.loc[train,"month"].max()>=meta.loc[test,"month"].min():
        raise ValueError("Leakage! non-strict training chronology")
    if not np.array_equal(X0,X1[:,:X0.shape[1]]):
        raise ValueError("B1 baseline shared features mutated")
    fit_rate=float(np.mean(y[train]))
    base=np.full(int(test.sum()),fit_rate,dtype=float)
    p0=rf_predict(X0,y,train,test)
    p1=rf_predict(X1,y,train,test)
    yt=y[test]
    months=meta.loc[test,"month"].to_numpy()
    scores={"B0_cvli_only":score(yt,p0),
            "B1_cvli_plus_OBSERVED_cvp":score(yt,p1),
            "naive_2025_training_positive_frequency":score(yt,base)}
    for key,p in (("B0_cvli_only",p0),("B1_cvli_plus_OBSERVED_cvp",p1)):
        scores[key]["calibration"]=reliability(yt,p)
    brier_naive=scores["naive_2025_training_positive_frequency"]["brier"]
    if brier_naive<=0:raise ValueError("Bad reference")
    skill={
      "B0_Brier_skill_vs_pre_2026_constant":as_float(1-scores["B0_cvli_only"]["brier"]/brier_naive),
      "B1_Brier_skill_vs_pre_2026_constant":as_float(1-scores["B1_cvli_plus_OBSERVED_cvp"]["brier"]/brier_naive),
      "B1_minus_B0_Brier":as_float(scores["B1_cvli_plus_OBSERVED_cvp"]["brier"]-
                                    scores["B0_cvli_only"]["brier"]),
      "train_positive_rate":as_float(fit_rate),
      "test_positive_rate":as_float(np.mean(yt)),
    }
    qr=[]
    for quarter in ((1,2,3),(4,5,6),(7,8,9)):
        use=np.isin(months,[f"2026-{i:02d}" for i in quarter])
        qlabel=f"2026Q{quarter[0]//3+1}"  # map 1,4,7 to 1,2,3
        qr.append({"quarter":qlabel,"B0":score(yt[use],p0[use]),
                   "B1":score(yt[use],p1[use]),
                   "naive":score(yt[use],base[use])})
    diag=month_diagnostics(yt,p0,p1,base,months)
    sampling=sampled_bootstrap(yt,p0,p1,base,months)
    # Independently corroborated published official first-quarter
    # numbers — only as human reference and never source data.
    # SSPDS press 2026-04-07: 87 CVLIs Fortaleza 2026Q1.
    api_firstquarter=int(ref["cvli"][12:15].sum())
    official_firstquarter=87
    official_july2025=53
    official_july2026=20
    if api_firstquarter!=official_firstquarter:
        raise ValueError("Independent first-quarter CVLI reference disagrees")
    if (int(ref["cvli"][6].sum()),int(ref["cvli"][18].sum()))!=(
        official_july2025,official_july2026):
        raise ValueError("Official July CVLI crosscheck disagrees")
    doc={
       "schema":"CRTF_R620_CALIBRATION_TEMPORAL_STABILITY_FIXED_R619_V1",
       "method":"diagnostic only, refit same R619 B0 and B1 once on pre-2026 outcomes",
       "train_outcomes":"2025-04 to 2025-12",
       "evaluate_outcomes":"2026-01 to 2026-09",
       "no_new_hyperparameters_or_models_tuned":True,
       "naive_baseline":"single positive rate measured from 2025 TRAIN only",
       "no_recalibration_fitted_on_2026":True,
       "scores":scores,
       "Brier_skill_and_prevalence":skill,
       "quarterly_metrics":qr,
       "monthly_diagnostics":diag,
       "descriptive_uncertainty":sampling,
       "external_CVLI_count_only_integrity_checks":{
          "Fortaleza_2026_Q1_CVLI_Status":api_firstquarter,
          "Fortaleza_2026_Q1_official_SSPDS_press":87,
          "Fortaleza_July_2025_Status":53,
          "Fortaleza_July_2026_Status":20,
          "publication_q1":"https://www.ce.gov.br/sspds/2026/04/07/ceara-encerra-marco-com-reducao-de-449-no-indice-de-mortes-violentas-roubos-tambem-cairam-462/",
          "publication_july":"https://www.ce.gov.br/sspds/2026/10/05/ceara-apresenta-reducao-de-519-nos-crimes-contra-a-vida-em-julho-de-2026/",
          "aggregated_external_reference_never_used_as_model_feature_or_target":True,
       },
       "source":"Status API CVLI 202/CVP 204 ONLY",
       "reference_geo":121,
       "CVLI_2026_remaining_months_not_independently_reconciled":True,
       "CVP_Status_partial_coverage":True,
       "CVP_missing_event_not_true_zero":True,
       "no_spatial_risk_rankings_or_individual_predictions_exported":True,
       "no_MYSQL_or_SSPDS_occurrence_rows_used":True,
       "2026_was_previously_explored_not_blind":True,
       "2027B1_not_opened":True,
       "NO_DEPLOY":True,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(doc,indent=2,ensure_ascii=False),encoding="utf8")
    return doc

if __name__=="__main__":
    r=run()
    print(json.dumps({
       "scores":{k:{a:b for a,b in v.items() if a!="calibration"}
                  for k,v in r["scores"].items()},
       "skill":r["Brier_skill_and_prevalence"],
       "quarters":[{ "quarter":q["quarter"],"B0":q["B0"],
          "B1":q["B1"],"naive_brier":q["naive"]["brier"]}
             for q in r["quarterly_metrics"]],
       "monthly":r["monthly_diagnostics"],
       "calibration_B0":r["scores"]["B0_cvli_only"]["calibration"],
       "uncertainty":r["descriptive_uncertainty"],
       "external_validation":r["external_CVLI_count_only_integrity_checks"],
    },ensure_ascii=False),flush=True)
