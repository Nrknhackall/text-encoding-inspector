"""Inspect text encoding and line endings without returning file contents."""
from __future__ import annotations
import argparse,codecs,json,sys
from pathlib import Path
from typing import Any
BOMS=((codecs.BOM_UTF32_LE,"utf-32"),(codecs.BOM_UTF32_BE,"utf-32"),(codecs.BOM_UTF8,"utf-8-sig"),(codecs.BOM_UTF16_LE,"utf-16"),(codecs.BOM_UTF16_BE,"utf-16"))

def _choose_encoding(path:Path,requested:str)->str:
    if requested!="auto": return requested
    with path.open("rb") as f: prefix=f.read(4)
    for marker,encoding in BOMS:
        if prefix.startswith(marker): return encoding
    return "utf-8"

def inspect(path:str|Path,encoding:str="auto")->dict[str,Any]:
    source=Path(path); size=source.stat().st_size; selected=_choose_encoding(source,encoding)
    crlf=lf=cr=controls=nuls=chars=0; pending_cr=False; last=""
    try:
        with source.open("r",encoding=selected,errors="strict",newline="") as f:
            while True:
                block=f.read(65536)
                if not block: break
                chars+=len(block); last=block[-1]
                controls+=sum(1 for c in block if (ord(c)<32 and c not in "\t\r\n") or ord(c)==127)
                nuls+=block.count("\0")
                i=0
                if pending_cr:
                    if block.startswith("\n"): crlf+=1; i=1
                    else: cr+=1
                    pending_cr=False
                while i<len(block):
                    if block[i]=="\r":
                        if i+1<len(block):
                            if block[i+1]=="\n": crlf+=1; i+=2
                            else: cr+=1; i+=1
                        else: pending_cr=True; i+=1
                    elif block[i]=="\n": lf+=1; i+=1
                    else: i+=1
        if pending_cr: cr+=1
        endings=sum(v>0 for v in (crlf,lf,cr))
        newline_kind="none" if endings==0 else "mixed" if endings>1 else "CRLF" if crlf else "LF" if lf else "CR"
        line_count=crlf+lf+cr+(1 if chars and last not in "\r\n" else 0)
        return {"file":str(source),"size_bytes":size,"encoding":selected,"decode_ok":True,"characters":chars,"lines":line_count,"newline":{"crlf":crlf,"lf":lf,"cr":cr,"kind":newline_kind},"control_characters":controls,"nul_characters":nuls,"suspected_binary":bool(nuls or (chars>=100 and controls/chars>0.01)),"complete":True,"error":None}
    except UnicodeDecodeError as exc:
        return {"file":str(source),"size_bytes":size,"encoding":selected,"decode_ok":False,"characters":chars,"lines":None,"newline":{"crlf":crlf,"lf":lf,"cr":cr,"kind":"partial"},"control_characters":controls,"nul_characters":nuls,"suspected_binary":True,"complete":False,"error":f"bytes cannot be decoded as {selected}"}

def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(description="Report text encoding and newline metadata without printing contents.")
    p.add_argument("file"); p.add_argument("--encoding",default="auto",help="auto or any Python codec name")
    p.add_argument("--format",choices=("text","json"),default="text"); a=p.parse_args(argv)
    try: result=inspect(a.file,a.encoding)
    except (OSError,LookupError) as exc:
        if a.format=="json": print(json.dumps({"file":a.file,"error":str(exc)},ensure_ascii=True,indent=2))
        else: print(f"error: {exc}",file=sys.stderr)
        return 2
    if a.format=="json": print(json.dumps(result,ensure_ascii=True,indent=2))
    else:
        n=result["newline"]
        print(f"encoding={result['encoding']} decode_ok={result['decode_ok']} bytes={result['size_bytes']} characters={result['characters']}")
        print(f"lines={result['lines']} newline={n['kind']} (CRLF={n['crlf']} LF={n['lf']} CR={n['cr']})")
        print(f"control_characters={result['control_characters']} NUL={result['nul_characters']} suspected_binary={result['suspected_binary']}")
        if result["error"]: print("incomplete: "+result["error"],file=sys.stderr)
    return 0 if result["complete"] and not result["suspected_binary"] else 1
if __name__=="__main__": raise SystemExit(main())
