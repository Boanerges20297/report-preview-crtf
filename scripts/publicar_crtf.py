"""Prepare aggregated operational CRTF publication for screenshot/Telegram.

Fail closed when no synchronized geometry, no fabrication of territorial
results. No git push and no Telegram messages are sent by this script.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.crtf.arte.runtime import ARTELiveRuntime
from src.crtf.paths import DEFAULT_CONSOLIDATED,DEFAULT_ARTE_REGISTRY
from src.crtf.publication import build_publication,format_telegram,serialize

OUTPUT=ROOT/"data/runtime/publicacao/crtf_operational_v1.json"
TELEGRAM_PREVIEW=ROOT/"data/runtime/publicacao/crtf_telegram_preview.txt"


def atomic_write(path:Path,data:bytes):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,
                                         prefix=".crtf_",suffix=".tmp") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            temp=Path(f.name)
        os.replace(temp,path)
        temp=None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def prepare(*,as_of=None):
    runtime=ARTELiveRuntime(csv_path=DEFAULT_CONSOLIDATED,
                            registry_path=DEFAULT_ARTE_REGISTRY,
                            city="FORTALEZA",crime_type="CVLI")
    # Request 2 frames to avoid heavy visual processing; only the official
    # progress-matched states and polygons are allowed into publication.
    source=runtime.bundle(as_of=as_of,frames=2)
    payload=build_publication(source)
    return payload,format_telegram(payload)


def main(argv=None):
    ap=argparse.ArgumentParser(description="CRTF operational publication (fails unless synchronized).")
    ap.add_argument("--as-of",help="Optional ISO date, for audit; defaults to latest observed")
    ap.add_argument("--aplicar",action="store_true",
                    help="Write versioned public aggregate snapshot and Telegram draft locally.")
    ap.add_argument("--output",default=str(OUTPUT),help="Local output staging JSON path.")
    args=ap.parse_args(argv)
    try:
        snapshot,telegram=prepare(as_of=args.as_of)
    except (FileNotFoundError,ValueError) as exc:
        raise SystemExit("Publicação CRTF bloqueada: "+str(exc)) from None
    b=serialize(snapshot)
    digest=sha256(b).hexdigest()
    if args.aplicar:
        atomic_write(Path(args.output),b)
        atomic_write(TELEGRAM_PREVIEW,(telegram+"\n").encode("utf-8"))
    print(json.dumps({
        "contract":snapshot["contract"],
        "geometry_version":snapshot["geometry_version"],
        "as_of":snapshot["as_of"],
        "territories":len(snapshot["territories"]),
        "sha256":digest,
        "status":"STAGED_LOCAL_ONLY" if args.aplicar else "VALIDATED_DRY_RUN",
        "target":str(args.output) if args.aplicar else None,
        "telegram_sent":False,"screenshot_published":False
    },ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
