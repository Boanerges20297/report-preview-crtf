"""Read-only CRTF data readiness audit. NEVER trains models or publishes output."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.model_readiness import assess_coverage,official_npz_monthly

DEFAULT_CSV=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/crtf_prontidao_modelos.json"


def run(csv_path=DEFAULT_CSV,official_npz=None,*,save=False):
    source=pd.read_csv(csv_path,usecols=["id_evento","cidade","tipo","data"],
                       dtype={"id_evento":"string"},low_memory=False)
    official=official_npz_monthly(official_npz) if official_npz else None
    result=assess_coverage(source,official_months=official)
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result


def main():
    ap=argparse.ArgumentParser(description="Only assess historical coverage; no training or publishing.")
    ap.add_argument("--fonte",default=str(DEFAULT_CSV))
    ap.add_argument("--referencia-sspds-npz",help="Verified 121-bairro monthly tensor, optional")
    ap.add_argument("--salvar",action="store_true",help="Write audit in ignored data/runtime folder.")
    opts=ap.parse_args()
    result=run(Path(opts.fonte),opts.referencia_sspds_npz,save=opts.salvar)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
