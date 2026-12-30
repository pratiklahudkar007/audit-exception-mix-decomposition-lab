"use strict";
const $=id=>document.getElementById(id), pp=x=>x==null?"—":(x>0?"+":"")+(100*x).toFixed(2)+" pp", rate=x=>x==null?"—":(100*x).toFixed(2)+"%", range=x=>x==null?"—":pp(x[0])+" to "+pp(x[1]);
let data,bench;
const node=(tag,val,cls)=>{const el=document.createElement(tag);el.textContent=val;if(cls)el.className=cls;return el};
async function get(url){let r=await fetch(url);if(!r.ok)throw Error("Unable to analyze; check input.");return r.json()}
function render(){let d=data;const cards=$("cards");cards.replaceChildren();
 for(const [title,val,sub] of [["Crude change",pp(d.raw_delta),rate(d.raw0)+" → "+rate(d.raw1)],["Standardized change",pp(d.standard_delta),"95% interval: "+range(d.standard_ci)],["Review status",d.status,d.reversal?"Opposing directions: inspect mix":d.reason]]){let e=node("div","",d.status==="HOLD"?"card warn":"card");e.append(node("small",title),node("b",val),node("small",sub));cards.append(e)}
 $("status").textContent=d.reason;let root=$("bridge");root.replaceChildren();
 const vals=[["Within-segment",d.rate_effect],["Composition",d.mix_effect],["Crude total",d.raw_delta]];let mx=Math.max(.001,...vals.map(x=>Math.abs(x[1]||0)));
 for(let [k,v] of vals){let row=node("div","","bridge"),track=node("div","","track"),bar=node("div","",v<0?"bar neg":"bar");if(v!=null){let width=Math.abs(v)/mx*48;bar.style.width=width+"%";bar.style.left=(v<0?50-width:50)+"%";track.append(bar)}row.append(node("span",k),track,node("b",pp(v)));root.append(row)}
 let tbody=$("table");tbody.replaceChildren();for(const r of d.rows){let tr=document.createElement("tr");[r.segment,r.n0,r.n1,rate(r.w0),rate(r.w1),rate(r.r0),rate(r.r1),pp(r.rate),pp(r.mix)].forEach(v=>tr.append(node("td",v)));tbody.append(tr)}
 renderBench();
}
function renderBench(){if(!bench||!data)return;let b=bench.scenarios[data.scenario],root=$("bench");root.replaceChildren();let grid=node("div","","benchgrid");for(const [v,k] of [[pp(b.mean_raw),"Mean crude change"],[pp(b.mean_standard),"Mean standardized change"],[pp(b.standard_oracle),"Fixed-mix oracle"],[rate(b.coverage),"95% interval coverage"],[rate(b.reversal),"Opposing directions"],[b.holds+" / "+bench.repeats,"Noncomparable holds"]]){let e=node("div","");e.append(node("strong",v),node("small",k));grid.append(e)}root.append(grid);if(b.raw_rmse_to_fixed_target!=null)root.append(node("p","RMSE to fixed-mix target (not the crude estimand): "+pp(b.raw_rmse_to_fixed_target)+" raw vs "+pp(b.standardized_rmse)+" standardized."))}
async function analyze(){let button=$("form").querySelector("button");button.disabled=true;$("status").textContent="Analyzing…";try{let params=new URLSearchParams({scenario:$("scenario").value,reference:$("reference").value,seed:$("seed").value});data=await get("/api/review?"+params);$("download").href="/api/evidence.csv?"+params;render()}catch(e){$("status").textContent=e.message}finally{button.disabled=false}}
$("form").addEventListener("submit",e=>{e.preventDefault();analyze()});get("/api/benchmark").then(x=>{bench=x;renderBench()}).catch(e=>{$("bench").textContent=e.message});analyze();
