"""R6.18 public SSPDS 2024 provenance: only immutable public-file metadata."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data/raw/sspds_publicacoes/arquivo_web_2024"
RESEARCH=ROOT/"data/runtime/research"

def test_original_2024_archived_sources_match_2024_published_signatures():
    archived={
      "CVP_2024.xlsx":"e9e514ef56d2e801c411b8ef46765d30d234d907487e4d80f81d2a5799ea9225",
      "Lei-Maria-da-Penha_2024-2.xlsx":"ff94d1ad14e1a7b09657f2cd74d06197ccfebec290dfd9710c1d6c0e281d843c",
      "Crimes-Sexuais_2024.xlsx":"4202d764a2fcbacd2770595efbc1a11889d47f276e42fe84ea012a990d07393c",
      "Arma-de-Fogo_2024.xlsx":"3880735f338c36cac99d5d2050420a0bc882ef3eebdfc17e5c38144ad6bb336c",
    }
    for name,expected in archived.items():
        p=RAW/name
        assert p.exists()
        assert zipfile.is_zipfile(p)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==expected


def test_2024_final_count_consistency_from_official_2009_2025():
    source=json.loads((RESEARCH/"r618_sspds_2024_official_xlsx_recovery.json").read_text(encoding="utf8"))
    assert source["status"]=="OFFICIAL_XLSX_2024_PRESENT_IN_2009_TO_2025"
    city={r["indicator"]:int(r["years_fortaleza_rows"]["2024"]) for r in source["sources"]}
    state={r["indicator"]:int(r["years_state_rows"]["2024"]) for r in source["sources"]}
    assert city["CVP"]==25085 and state["CVP"]==35657
    assert city["CVLI"]==834 and state["CVLI"]==3272
    assert city["LEI_MARIA_DA_PENHA"]==8959 and state["LEI_MARIA_DA_PENHA"]==25779
    assert city["FURTO"]==34700 and state["FURTO"]==60532
    assert city["CRIMES_SEXUAIS"]==604 and state["CRIMES_SEXUAIS"]==2044
    assert all(not r["contains_bairro_column_verifiable_from_header"] for r in source["sources"])
    assert source["no_status_mysql_row_merging"]


def test_original_2024_snapshot_ends_in_september_not_december():
    old=json.loads((RESEARCH/"r618_2024_vintage_month_coverage.json").read_text(encoding="utf8"))["sources"]
    assert len(old)==4
    for record in old:
        assert record["first_month_with_fortaleza_rows"]=="2024-01"
        assert record["last_month_with_fortaleza_rows"]=="2024-09"
        assert record["old_vintage_not_full_year"]
        assert all(record["by_month_2024"][f"2024-{m:02d}"]==0 for m in (10,11,12))


def test_asof_change_2024_april_cvp_and_arms_metadata_only():
    change=json.loads((RESEARCH/"r618_official_vintage_revision_audit.json").read_text(encoding="utf8"))
    by={x["indicator"]:x for x in change["indicators"]}
    assert by["CVP"]["changed_months"]==[{
        "month":"2024-04","old_vintage":2217,
        "current_vintage":2211,"delta_current_minus_old":-6}]
    assert by["LEI_MARIA_DA_PENHA"]["changed_month_count"]==0
    assert by["CRIMES_SEXUAIS"]["changed_month_count"]==0
    assert len(by["ARMAS_APREENSAO_ROWS"]["changed_months"])==3


def test_2024_page_archived_and_2024_source_xlsx_files_found():
    pages=json.loads((RESEARCH/"r618_wayback_2024_excel_links.json").read_text(encoding="utf8"))
    assert pages[0]["capture"]=="2024-11-03"
    assert pages[0]["link_count"]==11
    links=pages[0]["excel_links"]
    assert all("/2024/10/" in link and link.endswith(".xlsx") for link in links)
    assert any(link.endswith("/CVP_2024.xlsx") for link in links)
    assert any(link.endswith("/Lei-Maria-da-Penha_2024-2.xlsx") for link in links)
