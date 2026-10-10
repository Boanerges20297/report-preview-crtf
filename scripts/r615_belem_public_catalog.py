"""Inspect the public Pred2Town aggregate, never source incident records."""
from pathlib import Path
import pandas as pd
import json

p=Path(__file__).resolve().parents[1]/"data/runtime/research/r615_public_belem.csv"

def inspect():
    df=pd.read_csv(p,sep=";")
    cols={str(c).casefold() for c in df.columns}
    return {
      "shape":list(df.shape),
      "columns":list(map(str,df.columns)),
      "class_counts":{str(k):int(v) for k,v in df["Class"].value_counts().items()},
      "has_explicit_calendar_year":bool(cols.intersection(
          {"year","ano","year_crb","ano_crb"})),
      "has_explicit_bairro":bool(cols.intersection(
          {"bairro","bairro_crb","neighborhood"})),
      "has_month_only":"mes_num_crb" in cols,
      "suitable_for_true_year_forward_validation":False,
    }

if __name__=="__main__":
    print(json.dumps(inspect(),ensure_ascii=False))
