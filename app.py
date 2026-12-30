from pathlib import Path
import csv,io,json
from typing import Literal
from fastapi import FastAPI,Query
from fastapi.responses import FileResponse,StreamingResponse
from mix import replay
BASE=Path(__file__).parent
app=FastAPI(title="Audit Exception Mix Decomposition Lab")
Scenario=Literal["mix_reversal","control_deterioration","mix_only","missing_segment"]
Reference=Literal["baseline","pooled","equal"]
@app.get("/")
def home():return FileResponse(BASE/"index.html")
@app.get("/style.css")
def css():return FileResponse(BASE/"style.css",media_type="text/css")
@app.get("/ui.js")
def js():return FileResponse(BASE/"ui.js",media_type="text/javascript")
@app.get("/api/benchmark")
def benchmark():return json.loads((BASE/"benchmark.json").read_text())
@app.get("/api/review")
def review(seed:int=Query(44,ge=0,le=2147483647),scenario:Scenario="mix_reversal",reference:Reference="baseline"):
    return replay(seed,scenario,reference)
@app.get("/api/evidence.csv")
def evidence(seed:int=Query(44,ge=0,le=2147483647),scenario:Scenario="mix_reversal",reference:Reference="baseline"):
    d=replay(seed,scenario,reference)
    stream=io.StringIO();w=csv.writer(stream)
    keys=["segment","n0","n1","e0","e1","w0","w1","ref","r0","r1","rate","mix","standard"]
    w.writerow(["seed","scenario","reference","status"]+keys)
    for r in d["rows"]:w.writerow([seed,scenario,reference,d["status"]]+[r.get(k) for k in keys])
    return StreamingResponse(iter([stream.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=audit-rate-evidence.csv"})
