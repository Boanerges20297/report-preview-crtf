"""Deliver an already-validated CRTF territorial bulletin to Telegram.

Default is preview only. --enviar is required AND target chat_id must be
explicitly allowlisted. Never reads/sends operational raw CSV or faction KML.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import os
import sys
import json

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.publication import format_telegram,SCHEMA
from scripts.publicar_crtf import OUTPUT


def load_approved_message(path=OUTPUT):
    document=json.loads(Path(path).read_text(encoding="utf8"))
    if document.get("contract")!=SCHEMA:
        raise RuntimeError("Unknown CRTF operational snapshot; refusal to send.")
    return format_telegram(document)


def send(*,text:str,chat_id:str,token:str,allowlist:str,transport=None):
    if not token or not str(chat_id).strip():
        raise RuntimeError("Telegram token/chat are required.")
    allowed={x.strip() for x in allowlist.split(",") if x.strip()}
    if str(chat_id) not in allowed:
        raise RuntimeError("Telegram destination is not on the authorized CRTF allowlist.")
    if "Transições territoriais observadas" not in text or len(text)>4096:
        raise RuntimeError("Not an approved CRTF bulletin or too long.")
    if transport is None:
        import requests
        transport=requests.post
    response=transport(f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id":str(chat_id),"text":text,"disable_web_page_preview":True},
            timeout=25)
    response.raise_for_status()
    data=response.json()
    if data.get("ok") is not True:
        raise RuntimeError("Telegram did not confirm sending.")
    return True


def main(argv=None):
    ap=argparse.ArgumentParser(description="Telegram CRTF bulletin from staged aggregate.")
    ap.add_argument("--enviar",action="store_true",help="Explicitly send to allowlisted chat.")
    ap.add_argument("--chat-id",default="",help="Authorized destination ID")
    ap.add_argument("--arquivo",default=str(OUTPUT))
    args=ap.parse_args(argv)
    message=load_approved_message(args.arquivo)
    if not args.enviar:
        print(message)
        print("\nPRÉVIA: nenhuma mensagem foi enviada.")
        return
    token=os.getenv("TELEGRAM_BOT_TOKEN","")
    approved=os.getenv("CRTF_TELEGRAM_CHAT_IDS","")
    if send(text=message,chat_id=args.chat_id,token=token,allowlist=approved):
        print("Telegram confirmou envio do boletim agregado CRTF.")


if __name__=="__main__":
    main()
