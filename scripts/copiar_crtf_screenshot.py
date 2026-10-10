"""Stage CRTF data locally; if screenshot checkout is absent, publish to Git remote.

Existing local checkout: idempotent, atomic write in public/data only.
Absent checkout: planned ephemeral clone of screenshot Git remote with
single-file idempotent commit, but REMOTE WRITES ARE DISABLED while CRTF
prediction/risk models remain unvalidated. Dry run inspects remote UI only.
Dry-run by default; --aplicar enables writes. No raw CVLI, KML, facções.
No forced push, merges, or GitHub connector. No source branch modifications.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.publicar_crtf import OUTPUT, atomic_write
from src.crtf.publication import SCHEMA, STATES

# Verified on STI01. Only output JSON is written to the screenshot repository.
SCREENSHOT_REMOTE = "https://github.com/Boanerges20297/screenshot-report_preview.git"
DEFAULT_SCREENSHOT = Path(os.getenv("CRTF_SCREENSHOT_LOCAL_REPO", str(ROOT.parent / "screenshot-report_preview")))
REMOTE_BRANCH = "main"
# Forecast/risk models are not validated yet: forbid remote mutations.
# Turn on only after a reviewed scientific readiness gate and source contract.
REMOTE_PUBLICATION_ENABLED = False
SNAPSHOT_RELATIVE = Path("public/data/crtf_operational_v1.json")
_ALLOWED_PUBLIC_FIELDS = {
    "contract", "method", "geography", "category", "as_of",
    "period_id", "reference_period_id", "elapsed_days", "geometry_version",
    "summary", "territories", "geometry", "limitations",
}
_ALLOWED_TERRITORY_FIELDS = {
    "territory_id", "state", "previous_rank", "current_rank",
    "current_cvli", "reference_cvli",
}


def _check_snapshot(raw: bytes) -> dict:
    """Fail closed on malformed or nonaggregate content before any file mutation."""
    doc = json.loads(raw)
    if not isinstance(doc, dict) or set(doc) != _ALLOWED_PUBLIC_FIELDS:
        raise RuntimeError("CRTF public contract fields invalid or unexpected")
    if doc.get("contract") != SCHEMA or doc.get("category") != "CVLI":
        raise RuntimeError("CRTF publication category/contract mismatch")
    if doc.get("geography") != "Fortaleza/CE" or not doc.get("geometry_version"):
        raise RuntimeError("CRTF geography/version not recognized")
    try:
        when = datetime.fromisoformat(doc["as_of"].replace("Z", "+00:00"))
    except (TypeError, ValueError, AttributeError):
        raise RuntimeError("CRTF observation date missing or invalid") from None
    normalized_when = when if when.tzinfo else when.replace(tzinfo=timezone.utc)
    if normalized_when.astimezone(timezone.utc) > datetime.now(timezone.utc):
        raise RuntimeError("CRTF as_of in the future; refusing publication")
    items = doc.get("territories")
    features = doc.get("geometry", {}).get("features", [])
    geo = doc.get("geometry", {})
    if not isinstance(items, list) or len(items) != 35 or \
       not isinstance(geo, dict) or set(geo) != {"type", "features"} or \
       geo.get("type") != "FeatureCollection" or len(features) != 35:
        raise RuntimeError("CRTF snapshot must include 35 territories and polygons")
    ids = []
    summary = {key: 0 for key in STATES}
    for record in items:
        if not isinstance(record, dict) or set(record) != _ALLOWED_TERRITORY_FIELDS:
            raise RuntimeError("Unexpected private territorial fields in CRTF output")
        ident = record["territory_id"]
        if not isinstance(ident, str) or not ident.startswith("A") or record["state"] not in STATES:
            raise RuntimeError("Invalid territorial state in public CRTF output")
        ids.append(ident)
        summary[record["state"]] += 1
        for key in ("previous_rank", "current_rank"):
            val = record[key]
            if not isinstance(val, (int, float)) or not 0 <= val <= 1:
                raise RuntimeError("Invalid rank in public snapshot")
        for key in ("current_cvli", "reference_cvli"):
            val = record[key]
            if type(val) is not int or val < 0:
                raise RuntimeError("Invalid event counts in public snapshot")
    if len(set(ids)) != 35 or summary != doc["summary"]:
        raise RuntimeError("CRTF territorial IDs/summary mismatch")
    geo_ids = []
    for feat in features:
        if not isinstance(feat, dict) or set(feat) != {"type", "properties", "geometry"}:
            raise RuntimeError("Unexpected geographic data in CRTF output")
        if feat["type"] != "Feature" or not isinstance(feat["properties"], dict) or \
           set(feat["properties"]) != {"territory_id"} or \
           feat["geometry"].get("type") not in ("Polygon", "MultiPolygon"):
            raise RuntimeError("Nonaggregate geometry found in CRTF publication")
        geo_ids.append(feat["properties"]["territory_id"])
    if sorted(geo_ids) != sorted(ids):
        raise RuntimeError("CRTF geometry mismatch")
    return doc


def _git(*args, cwd=None, env=None, check=True):
    process = subprocess.run(
        ["git", *[str(arg) for arg in args]],
        cwd=cwd, env=env, capture_output=True, text=True, check=False,
        timeout=90,
    )
    if check and process.returncode:
        raise RuntimeError(
            f"Git command failed ({args[0]}): exit {process.returncode}. "
            "No screenshot publication confirmed."
        )
    return process


def _github_git_environment():
    """No interactive credential prompts in scheduled/headless exports."""
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "Never"
    env["GIT_ASKPASS"] = ""
    return env


def _snapshot_date(doc):
    dt = datetime.fromisoformat(doc["as_of"].replace("Z", "+00:00"))
    return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _compare(current: bytes | None, incoming: bytes) -> str:
    if current is None:
        return "CHANGED"
    if sha256(current).digest() == sha256(incoming).digest():
        return "UNCHANGED"
    prior = _check_snapshot(current)
    proposed = _check_snapshot(incoming)
    if _snapshot_date(proposed) < _snapshot_date(prior):
        raise RuntimeError("New CRTF snapshot is older than already published observation")
    if _snapshot_date(proposed) == _snapshot_date(prior):
        raise RuntimeError("Same as_of with different CRTF content. Review before replacement")
    return "CHANGED"


def _frontend_ready(repo: Path):
    """Do not publish a snapshot consumed by no UI on the deployed branch."""
    page = repo / "crtf.html"
    component = repo / "src/components/CRTFOperationalApp.tsx"
    if not (repo / "package.json").is_file() or not page.is_file() or not component.is_file():
        raise RuntimeError(
            "Screenshot repository lacks the CRTF page; first integrate the "
            "CRTF UI into its target branch"
        )
    if "crtf_operational_v1.json" not in component.read_text(encoding="utf8"):
        raise RuntimeError("Screenshot CRTF UI does not consume its expected public snapshot")


def stage_file(snapshot_file, repo, *, apply=False):
    """Existing workflow: local screenshot Git worktree, with idempotent writes."""
    repo = Path(repo).resolve()
    if not (repo / ".git").exists():
        raise RuntimeError("Local screenshot path is present but not a Git repository")
    _frontend_ready(repo)
    branch = _git("-C", repo, "branch", "--show-current").stdout.strip()
    if branch != "main" and not branch.startswith("feat/crtf-"):
        raise RuntimeError("Screenshot local staging refused outside main or an isolated CRTF feature branch")
    incoming = Path(snapshot_file).read_bytes()
    doc = _check_snapshot(incoming)
    target = repo / SNAPSHOT_RELATIVE
    existing = target.read_bytes() if target.is_file() else None
    action = _compare(existing, incoming)
    if apply and action == "CHANGED":
        atomic_write(target, incoming)
    return {
        "destination": str(target),
        "source": "local_screenshot_checkout",
        "branch": branch,
        "status": "UNCHANGED" if action == "UNCHANGED" else
                  ("STAGED_LOCALLY" if apply else "DRY_RUN"),
        "sha256": sha256(incoming).hexdigest(),
        "territories": len(doc["territories"]),
        "git_committed": False, "pushed": False, "published_to_vercel": False,
    }


def _remote_once(snapshot_file, *, remote_url, branch, apply):
    incoming = Path(snapshot_file).read_bytes()
    doc = _check_snapshot(incoming)
    with tempfile.TemporaryDirectory(prefix="crtf-screenshot-remote-") as temp:
        repo = Path(temp) / "remote"
        env = _github_git_environment()
        # Current remote branch HEAD only; no merges or force pushes.
        _git("clone", "--quiet", "--single-branch", "--depth", "1",
             "--branch", branch, remote_url, repo, env=env)
        _frontend_ready(repo)
        target = repo / SNAPSHOT_RELATIVE
        existing = target.read_bytes() if target.is_file() else None
        action = _compare(existing, incoming)
        result = {
            "destination": str(SNAPSHOT_RELATIVE),
            "source": "remote_screenshot_repo",
            "remote_branch": branch,
            "status": "UNCHANGED" if action == "UNCHANGED" else
                      ("DRY_RUN_REMOTE" if not apply else "PENDING_REMOTE_COMMIT"),
            "sha256": sha256(incoming).hexdigest(),
            "territories": len(doc["territories"]),
            "git_committed": False, "pushed": False,
        }
        if action == "UNCHANGED" or not apply:
            return result

        name = _git("-C", ROOT, "config", "--get", "user.name", check=False).stdout.strip()
        email = _git("-C", ROOT, "config", "--get", "user.email", check=False).stdout.strip()
        if not name or not email:
            # Mirror the already-configured screenshot Git identity; no new
            # identity is invented and no secret is copied into the repository.
            existing_repo = ROOT.parent / "screenshot-report_preview"
            if existing_repo.is_dir():
                name = name or _git("-C", existing_repo, "config", "--get",
                                    "user.name", check=False).stdout.strip()
                email = email or _git("-C", existing_repo, "config", "--get",
                                      "user.email", check=False).stdout.strip()
        if not name or not email:
            raise RuntimeError("Git author identity not configured; remote screenshot left unchanged")
        _git("-C", repo, "config", "user.name", name, env=env)
        _git("-C", repo, "config", "user.email", email, env=env)
        atomic_write(target, incoming)
        _git("-C", repo, "add", "--", SNAPSHOT_RELATIVE, env=env)
        staged = _git("-C", repo, "diff", "--cached", "--quiet", "--",
                      SNAPSHOT_RELATIVE, env=env, check=False)
        if staged.returncode == 0:
            result["status"] = "UNCHANGED"
            return result
        if staged.returncode != 1:
            raise RuntimeError("Cannot verify staged CRTF difference")
        _git("-C", repo, "commit", "--quiet",
             "-m", f"data(crtf): atualizar snapshot territorial {doc['as_of'][:10]}",
             "--", SNAPSHOT_RELATIVE, env=env)
        result["git_committed"] = True
        push = _git("-C", repo, "push", "origin",
                    f"HEAD:refs/heads/{branch}", env=env, check=False)
        if push.returncode:
            # No automatic merge or 'ours' resolution: concurrent publication
            # must be reviewed to avoid replacing fresher data.
            raise RuntimeError(
                "Remote screenshot push rejected (concurrent update/auth). "
                "No remote publication was confirmed."
            )
        result["pushed"] = True
        result["status"] = "PUBLISHED_GIT_REMOTE"
        return result


def publish_or_fallback(snapshot_file, local_repo=DEFAULT_SCREENSHOT, *,
                        apply=False, remote_url=SCREENSHOT_REMOTE,
                        remote_branch=REMOTE_BRANCH):
    """Local-first; missing local checkout => direct Git remote update.

    Dry run needs a real, validated snapshot. No silent fallback for an
    invalid local checkout or disconnected/unauthorized remote.
    """
    repo = Path(local_repo)
    if repo.exists():
        return stage_file(snapshot_file, repo, apply=apply)
    if remote_branch != "main":
        raise RuntimeError("Remote fallback is limited to the screenshot main branch")
    if apply and not REMOTE_PUBLICATION_ENABLED:
        raise RuntimeError(
            "Remote screenshot publication BLOCKED: CRTF forecast/risk contract "
            "is not yet scientifically validated. No GitHub write attempted."
        )
    return _remote_once(snapshot_file, remote_url=remote_url, branch=remote_branch,
                        apply=apply)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Local-first CRTF screenshot staging; absent local folder => Git remote fallback."
    )
    ap.add_argument("--arquivo", default=str(OUTPUT))
    ap.add_argument("--screenshot-dir", default=str(DEFAULT_SCREENSHOT),
                    help="Existing screenshot checkout. If this folder is absent, fallback writes to GitHub origin/main.")
    ap.add_argument("--aplicar", action="store_true",
                    help="Authorize local file update or remote Git commit/push if local path absent.")
    args = ap.parse_args(argv)
    print(json.dumps(publish_or_fallback(args.arquivo, args.screenshot_dir,
                                          apply=args.aplicar),
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
