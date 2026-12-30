"""Independent fictional transaction exception-rate comparisons."""
from pathlib import Path
import json
import numpy as np
SEGMENTS = ("Standard", "Enhanced", "High complexity", "Manual review")
SCENARIOS = ("mix_reversal","control_deterioration","mix_only","missing_segment")
P0=np.array([.015,.045,.12,.24])
N0=np.array([4800,3000,1500,700])
N_SHIFT=np.array([1800,2500,3000,2700])
N_STABLE=np.array([4800,3000,1500,700])

def design(scenario):
    if scenario=="mix_reversal": return N0,N_SHIFT,P0,P0*.8
    if scenario=="control_deterioration": return N0,N_STABLE,P0,P0*1.25
    if scenario=="mix_only": return N0,N_SHIFT,P0,P0
    if scenario=="missing_segment": return N0,np.array([2000,3000,5000,0]),P0,P0*.8
    raise ValueError("Unknown scenario")

def generate(seed,scenario):
    n0,n1,p0,p1=design(scenario)
    rng=np.random.default_rng(seed)
    return n0,n1,rng.binomial(n0,p0),rng.binomial(n1,p1)

def validate(n0,n1,e0,e1):
    arrays=[]
    for v in (n0,n1,e0,e1):
        a=np.asarray(v,dtype=float)
        if a.shape!=(4,) or not np.isfinite(a).all() or (a<0).any() or (a!=np.floor(a)).any(): raise ValueError("Four nonnegative integer counts required")
        arrays.append(a.astype(np.int64))
    n0,n1,e0,e1=arrays
    if not n0.sum() or not n1.sum() or (e0>n0).any() or (e1>n1).any(): raise ValueError("Invalid denominators or exception counts")
    return n0,n1,e0,e1

def decompose(n0,n1,e0,e1,reference="baseline",seed=44,reps=600):
    n0,n1,e0,e1=validate(n0,n1,e0,e1)
    if reference not in ("baseline","pooled","equal"): raise ValueError("Unknown reference")
    w0,w1=n0/n0.sum(),n1/n1.sum()
    raw0,raw1=e0.sum()/n0.sum(),e1.sum()/n1.sum()
    result={"status":"HOLD" if ((n0==0)|(n1==0)).any() else "COMPARABLE",
            "raw0":float(raw0),"raw1":float(raw1),"raw_delta":float(raw1-raw0),"reference":reference}
    weights={"baseline":w0,"pooled":(n0+n1)/(n0.sum()+n1.sum()),"equal":np.ones(4)/4}[reference]
    rows=[{"segment":SEGMENTS[i],"n0":int(n0[i]),"n1":int(n1[i]),"e0":int(e0[i]),"e1":int(e1[i]),
        "w0":float(w0[i]),"w1":float(w1[i]),"ref":float(weights[i]),
        "r0":float(e0[i]/n0[i]) if n0[i] else None,"r1":float(e1[i]/n1[i]) if n1[i] else None} for i in range(4)]
    result["rows"]=rows
    if result["status"]=="HOLD":
        result.update(standard_delta=None,standard_ci=None,rate_effect=None,mix_effect=None,rate_ci=None,mix_ci=None,reversal=None,reason="At least one predeclared segment lacks observations; do not silently renormalize or impute.")
        return result
    r0,r1=e0/n0,e1/n1
    avgw,avgr=(w1+w0)/2,(r1+r0)/2
    rate=avgw*(r1-r0);mix=avgr*(w1-w0)
    for i,row in enumerate(rows):row.update(rate=float(rate[i]),mix=float(mix[i]),standard=float(weights[i]*(r1[i]-r0[i])))
    # Parametric binomial bootstrap conditional on observed counts/strata, no model fitting.
    rng=np.random.default_rng(seed)
    b0=rng.binomial(n0,r0,size=(reps,4))/n0
    b1=rng.binomial(n1,r1,size=(reps,4))/n1
    def ci(v):return [float(x) for x in np.quantile(v,[.025,.975])]
    standard=float(weights@(r1-r0))
    result.update(standard0=float(weights@r0),standard1=float(weights@r1),standard_delta=standard,
      standard_ci=ci((b1-b0)@weights),rate_effect=float(rate.sum()),mix_effect=float(mix.sum()),
      rate_ci=ci((b1-b0)@avgw),mix_ci=ci((b1+b0)/2@(w1-w0)),
      reversal=bool((raw1-raw0)*standard<0),reason="Descriptive comparison only; fixed segments and conditional independent-binomial uncertainty.")
    return result

def replay(seed,scenario,reference="baseline",reps=600):
    n0,n1,e0,e1=generate(seed,scenario)
    return {"seed":seed,"scenario":scenario,**decompose(n0,n1,e0,e1,reference,seed+100000,reps)}

def benchmark(repeats=300,reps=450):
    results={}
    for s in SCENARIOS:
        n0,n1,p0,p1=design(s)
        truth_raw=float(n1@p1/n1.sum()-n0@p0/n0.sum())
        truth_std=float(n0/n0.sum()@(p1-p0))
        records=[replay(seed,s,"baseline",reps) for seed in range(51000,51000+repeats)]
        valid=[r for r in records if r["status"]=="COMPARABLE"]
        obj={"holds":len(records)-len(valid),"raw_oracle":truth_raw,"mean_raw":float(np.mean([r["raw_delta"] for r in records]))}
        if valid:
            raw=np.array([r["raw_delta"] for r in valid]);std=np.array([r["standard_delta"] for r in valid])
            obj.update(standard_oracle=truth_std,mean_standard=float(std.mean()),raw_rmse_to_fixed_target=float(np.sqrt(np.mean((raw-truth_std)**2))),
                       standardized_rmse=float(np.sqrt(np.mean((std-truth_std)**2))),
                       coverage=float(np.mean([r["standard_ci"][0]<=truth_std<=r["standard_ci"][1] for r in valid])),
                       reversal=float(np.mean([r["reversal"] for r in valid])),
                       raw_positive=float(np.mean(raw>0)),standard_positive=float(np.mean(std>0)),
                       mean_rate_component=float(np.mean([r["rate_effect"] for r in valid])),
                       mean_mix_component=float(np.mean([r["mix_effect"] for r in valid])))
        results[s]=obj
    return {"repeats":repeats,"bootstrap_reps":reps,"seed_start":51000,"scenarios":results}
if __name__=="__main__":
    Path(__file__).with_name("benchmark.json").write_text(json.dumps(benchmark(),indent=2)+"\n")
