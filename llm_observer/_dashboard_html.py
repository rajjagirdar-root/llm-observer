"""Self-contained SPA HTML for the LLM Observer dashboard."""

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LLM Observer</title>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#0f1117;--surface:#1a1d27;--surface2:#242838;--border:#2d3148;
  --text:#e2e8f0;--text2:#94a3b8;--text3:#64748b;
  --accent:#6366f1;--accent2:#818cf8;--success:#22c55e;--error:#ef4444;
  --warn:#f59e0b;--cost:#a78bfa;--mono:ui-monospace,SFMono-Regular,Menlo,monospace;
}
body{font-family:system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--text);line-height:1.5}
a{color:var(--accent2);text-decoration:none}
.container{max-width:1200px;margin:0 auto;padding:16px 24px}
header{background:var(--surface);border-bottom:1px solid var(--border);padding:12px 24px;display:flex;align-items:center;gap:16px;position:sticky;top:0;z-index:10}
header h1{font-size:18px;font-weight:600;color:var(--text)}
header .badge{font-size:11px;background:var(--accent);color:#fff;padding:2px 8px;border-radius:9999px}
header nav{margin-left:auto;display:flex;gap:12px}
header nav a{color:var(--text2);font-size:14px;padding:4px 8px;border-radius:6px}
header nav a:hover,header nav a.active{color:var(--text);background:var(--surface2)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:16px 0}
.card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:16px}
.card .label{font-size:12px;color:var(--text3);text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px}
.card .value{font-size:28px;font-weight:700;font-family:var(--mono)}
.card .value.cost{color:var(--cost)}
.card .value.error{color:var(--error)}
.card .value.success{color:var(--success)}
.chart-section{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:16px;margin:16px 0}
.chart-section h3{font-size:14px;color:var(--text2);margin-bottom:12px}
.bar-chart{display:flex;gap:4px;align-items:flex-end;height:120px;padding-top:8px}
.bar-chart .bar-col{display:flex;flex-direction:column;align-items:center;flex:1;gap:4px;min-width:0}
.bar-chart .bar{width:100%;max-width:48px;border-radius:4px 4px 0 0;transition:height .3s;min-height:2px}
.bar-chart .bar-label{font-size:10px;color:var(--text3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;text-align:center}
.bar-chart .bar-value{font-size:10px;color:var(--text2);font-family:var(--mono)}
.provider-bars{display:flex;flex-direction:column;gap:8px}
.provider-bar-row{display:flex;align-items:center;gap:12px}
.provider-bar-row .name{width:100px;font-size:13px;color:var(--text2);text-align:right;flex-shrink:0}
.provider-bar-row .track{flex:1;height:24px;background:var(--surface2);border-radius:4px;overflow:hidden;position:relative}
.provider-bar-row .fill{height:100%;border-radius:4px;display:flex;align-items:center;padding-left:8px;font-size:11px;font-family:var(--mono);color:#fff;min-width:fit-content;white-space:nowrap;transition:width .3s}
.provider-bar-row .stat{font-size:12px;color:var(--text3);width:100px;font-family:var(--mono);flex-shrink:0}
.search-bar{margin:16px 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.search-bar input{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:8px 12px;color:var(--text);font-size:14px;width:260px;outline:none}
.search-bar input:focus{border-color:var(--accent)}
.pill{display:inline-block;padding:3px 10px;border-radius:9999px;font-size:12px;cursor:pointer;border:1px solid var(--border);color:var(--text2);background:transparent;transition:all .15s}
.pill:hover{border-color:var(--accent)}
.pill.active{background:var(--accent);color:#fff;border-color:var(--accent)}
table{width:100%;border-collapse:collapse}
th{text-align:left;font-size:12px;color:var(--text3);text-transform:uppercase;letter-spacing:.05em;padding:8px 12px;border-bottom:1px solid var(--border);cursor:pointer;user-select:none}
th:hover{color:var(--text2)}
th .sort-arrow{font-size:10px;margin-left:4px}
td{padding:10px 12px;border-bottom:1px solid var(--border);font-size:13px}
tr:hover{background:var(--surface2)}
tr.clickable{cursor:pointer}
.mode-badge{display:inline-block;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.03em}
.mode-badge.test{background:#312e81;color:#a5b4fc}
.mode-badge.daily{background:#064e3b;color:#6ee7b7}
.mode-badge.weekly{background:#78350f;color:#fcd34d}
.mono{font-family:var(--mono);font-size:12px}
.back-btn{display:inline-flex;align-items:center;gap:6px;color:var(--text2);font-size:14px;margin-bottom:12px;cursor:pointer;padding:4px 0}
.back-btn:hover{color:var(--text)}
.timeline{display:flex;flex-direction:column;gap:8px;margin-top:16px}
.event-card{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:12px 16px;border-left:4px solid var(--accent);position:relative}
.event-card.error{border-left-color:var(--error)}
.event-card .ev-header{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:6px}
.event-card .ev-badge{display:inline-block;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;background:var(--surface2);color:var(--text2)}
.event-card .ev-badge.provider-anthropic{background:#1e1b4b;color:#a5b4fc}
.event-card .ev-badge.provider-ollama{background:#14532d;color:#86efac}
.event-card .ev-badge.provider-openai{background:#422006;color:#fbbf24}
.event-card .ev-op{font-weight:600;color:var(--text)}
.event-card .ev-stats{display:flex;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--text2);font-family:var(--mono)}
.event-card .ev-stats .cost{color:var(--cost)}
.event-card .ev-stats .err{color:var(--error)}
.event-card .latency-bar{margin-top:8px;height:4px;background:var(--surface2);border-radius:2px;overflow:hidden}
.event-card .latency-bar .fill{height:100%;background:var(--accent);border-radius:2px;transition:width .3s}
.event-card details{margin-top:8px}
.event-card summary{font-size:12px;color:var(--text3);cursor:pointer;user-select:none}
.event-card summary:hover{color:var(--text2)}
.event-card .preview{margin-top:6px;background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:10px;font-size:12px;font-family:var(--mono);color:var(--text2);max-height:300px;overflow:auto;white-space:pre-wrap;word-break:break-word}
.error-msg{margin-top:6px;padding:8px;background:#1c0f0f;border:1px solid #5c2020;border-radius:6px;color:var(--error);font-size:12px;font-family:var(--mono)}
.empty{text-align:center;padding:48px;color:var(--text3);font-size:14px}
@media(max-width:768px){
  .container{padding:12px}
  .cards{grid-template-columns:1fr 1fr}
  .search-bar input{width:100%}
  header{flex-wrap:wrap}
}
</style>
</head>
<body>
<header>
  <h1>LLM Observer</h1>
  <span class="badge">Dashboard</span>
  <nav>
    <a href="#/overview" id="nav-overview">Overview</a>
    <a href="#/runs" id="nav-runs">Runs</a>
  </nav>
</header>
<div class="container" id="app"></div>
<script>
(function(){
"use strict";
const $=id=>document.getElementById(id);
const app=$("app");
let DATA={overview:null,runs:null,runCache:{}};
let state={sort:"started_at",sortDir:-1,search:"",modeFilter:""};

async function api(path){
  const r=await fetch(path);
  if(!r.ok)throw new Error("API error "+r.status);
  return r.json();
}

function fmtCost(v){return v!=null?"$"+v.toFixed(4):"$0.00"}
function fmtTokens(v){if(!v)return"0";if(v>=1e6)return(v/1e6).toFixed(1)+"M";if(v>=1e3)return(v/1e3).toFixed(1)+"K";return String(v)}
function fmtMs(v){if(!v)return"0ms";if(v>=1e3)return(v/1e3).toFixed(1)+"s";return Math.round(v)+"ms"}
function fmtPct(v){return(v*100).toFixed(1)+"%"}
function fmtTime(iso){if(!iso)return"-";try{const d=new Date(iso);return d.toLocaleString()}catch{return iso}}
function esc(s){const d=document.createElement("div");d.textContent=s;return d.innerHTML}
function truncate(s,n){if(!s)return"";return s.length>n?s.slice(0,n)+"...":s}

function setActive(page){
  $("nav-overview").classList.toggle("active",page==="overview");
  $("nav-runs").classList.toggle("active",page==="runs"||page==="run-detail");
}

// ─── Overview ───
async function renderOverview(){
  setActive("overview");
  if(!DATA.overview)DATA.overview=await api("/api/overview");
  const d=DATA.overview;
  const providers=d.by_provider||{};
  const maxCalls=Math.max(...Object.values(providers).map(p=>p.calls),1);
  const timeline=d.cost_timeline||[];
  const maxCost=Math.max(...timeline.map(t=>t.cost),0.001);

  let providerHTML="";
  const colors={"anthropic":"#6366f1","ollama":"#22c55e","openai":"#f59e0b","google":"#3b82f6"};
  for(const[name,p]of Object.entries(providers)){
    const pct=Math.max((p.calls/maxCalls)*100,2);
    const c=colors[name]||"#6366f1";
    providerHTML+=`<div class="provider-bar-row">
      <span class="name">${esc(name)}</span>
      <div class="track"><div class="fill" style="width:${pct}%;background:${c}">${p.calls} calls</div></div>
      <span class="stat">${fmtCost(p.cost)}</span>
    </div>`;
  }

  let timeHTML="";
  for(const t of timeline){
    const pct=Math.max((t.cost/maxCost)*100,2);
    timeHTML+=`<div class="bar-col">
      <div class="bar-value">${fmtCost(t.cost)}</div>
      <div class="bar" style="height:${pct}%;background:var(--cost)"></div>
      <div class="bar-label">${esc(t.mode||"?")}</div>
    </div>`;
  }

  app.innerHTML=`
    <div class="cards">
      <div class="card"><div class="label">Total Runs</div><div class="value">${d.total_runs}</div></div>
      <div class="card"><div class="label">Total Cost</div><div class="value cost">${fmtCost(d.total_cost)}</div></div>
      <div class="card"><div class="label">Total Tokens</div><div class="value">${fmtTokens(d.total_tokens)}</div></div>
      <div class="card"><div class="label">Error Rate</div><div class="value ${d.error_rate>0?"error":"success"}">${fmtPct(d.error_rate)}</div></div>
    </div>
    <div class="chart-section"><h3>Provider Breakdown</h3><div class="provider-bars">${providerHTML||'<div class="empty">No data</div>'}</div></div>
    <div class="chart-section"><h3>Cost Over Time</h3><div class="bar-chart">${timeHTML||'<div class="empty">No data</div>'}</div></div>
  `;
}

// ─── Run List ───
async function renderRuns(){
  setActive("runs");
  if(!DATA.runs){
    const overview=DATA.overview||(DATA.overview=await api("/api/overview"));
    DATA.runs=overview.runs||[];
  }
  let runs=[...DATA.runs];
  const modes=[...new Set(runs.map(r=>r.mode).filter(Boolean))].sort();

  if(state.search){
    const q=state.search.toLowerCase();
    runs=runs.filter(r=>(r.run_id||"").toLowerCase().includes(q)||(r.pipeline_id||"").toLowerCase().includes(q)||(r.mode||"").toLowerCase().includes(q));
  }
  if(state.modeFilter){
    runs=runs.filter(r=>r.mode===state.modeFilter);
  }

  const dir=state.sortDir;
  runs.sort((a,b)=>{
    let va=a[state.sort],vb=b[state.sort];
    if(typeof va==="string")return va.localeCompare(vb)*dir;
    return((va||0)-(vb||0))*dir;
  });

  const arrow=dir>0?"\u25B2":"\u25BC";
  function th(key,label){
    const cls=state.sort===key?` <span class="sort-arrow">${arrow}</span>`:"";
    return `<th data-sort="${key}">${label}${cls}</th>`;
  }

  let rows="";
  for(const r of runs){
    const modeClass=r.mode||"test";
    rows+=`<tr class="clickable" data-run="${esc(r.run_id)}">
      <td class="mono">${esc((r.run_id||"").slice(0,12))}</td>
      <td><span class="mode-badge ${esc(modeClass)}">${esc(r.mode||"-")}</span></td>
      <td class="mono">${fmtTime(r.started_at)}</td>
      <td class="mono">${r.total_calls||0}</td>
      <td class="mono" style="color:var(--cost)">${fmtCost(r.total_cost_usd)}</td>
      <td class="mono">${fmtTokens((r.total_input_tokens||0)+(r.total_output_tokens||0))}</td>
      <td class="mono" style="color:${r.total_errors?"var(--error)":"var(--success)"}">${r.total_errors||0}</td>
      <td class="mono">${fmtMs(r.total_latency_ms)}</td>
    </tr>`;
  }

  let pills=`<span class="pill ${state.modeFilter?"":" active"}" data-mode="">All</span>`;
  for(const m of modes){
    pills+=` <span class="pill ${state.modeFilter===m?"active":""}" data-mode="${esc(m)}">${esc(m)}</span>`;
  }

  app.innerHTML=`
    <div class="search-bar">
      <input type="text" placeholder="Search runs..." id="run-search" value="${esc(state.search)}">
      ${pills}
    </div>
    <table>
      <thead><tr>
        ${th("run_id","Run ID")}
        ${th("mode","Mode")}
        ${th("started_at","Started")}
        ${th("total_calls","Calls")}
        ${th("total_cost_usd","Cost")}
        ${th("total_input_tokens","Tokens")}
        ${th("total_errors","Errors")}
        ${th("total_latency_ms","Duration")}
      </tr></thead>
      <tbody>${rows||'<tr><td colspan="8" class="empty">No runs found</td></tr>'}</tbody>
    </table>
  `;

  $("run-search").addEventListener("input",e=>{state.search=e.target.value;renderRuns()});
  app.querySelectorAll("th[data-sort]").forEach(th=>{
    th.addEventListener("click",()=>{
      const key=th.dataset.sort;
      if(state.sort===key)state.sortDir*=-1;
      else{state.sort=key;state.sortDir=-1}
      renderRuns();
    });
  });
  app.querySelectorAll(".pill[data-mode]").forEach(p=>{
    p.addEventListener("click",()=>{state.modeFilter=p.dataset.mode;renderRuns()});
  });
  app.querySelectorAll("tr.clickable").forEach(tr=>{
    tr.addEventListener("click",()=>{location.hash="#/runs/"+tr.dataset.run});
  });
}

// ─── Run Detail ───
async function renderRunDetail(runId){
  setActive("run-detail");
  if(!DATA.runCache[runId]){
    DATA.runCache[runId]=await api("/api/runs/"+encodeURIComponent(runId));
  }
  const data=DATA.runCache[runId];
  if(!data||!data.summary){
    app.innerHTML=`<div class="empty">Run not found: ${esc(runId)}</div>`;
    return;
  }
  const s=data.summary;
  const events=data.events||[];
  const maxLat=Math.max(...events.map(e=>e.latency_ms||0),1);

  let providerHTML="";
  for(const p of (s.by_provider||[])){
    const colors={"anthropic":"#6366f1","ollama":"#22c55e","openai":"#f59e0b","google":"#3b82f6"};
    const c=colors[p.provider]||"#6366f1";
    const maxCalls=Math.max(...(s.by_provider||[]).map(x=>x.call_count),1);
    const pct=Math.max((p.call_count/maxCalls)*100,4);
    providerHTML+=`<div class="provider-bar-row">
      <span class="name">${esc(p.provider)}</span>
      <div class="track"><div class="fill" style="width:${pct}%;background:${c}">${p.call_count} calls</div></div>
      <span class="stat">${fmtCost(p.total_cost_usd)}</span>
    </div>`;
  }

  let evHTML="";
  for(const ev of events){
    const isErr=!ev.success;
    const provClass="provider-"+(ev.provider||"").toLowerCase();
    const latPct=Math.max(((ev.latency_ms||0)/maxLat)*100,1);
    let detailsHTML="";
    if(ev.input_preview){
      detailsHTML+=`<details><summary>Input Preview</summary><div class="preview">${esc(truncate(ev.input_preview,2000))}</div></details>`;
    }
    if(ev.output_preview){
      detailsHTML+=`<details><summary>Output Preview</summary><div class="preview">${esc(truncate(ev.output_preview,2000))}</div></details>`;
    }
    let errHTML="";
    if(isErr&&ev.error_message){
      errHTML=`<div class="error-msg">${esc(ev.error_message)}</div>`;
    }
    evHTML+=`<div class="event-card${isErr?" error":""}">
      <div class="ev-header">
        <span class="ev-badge ${provClass}">${esc(ev.provider||"?")}</span>
        <span class="ev-badge">${esc(ev.model||"?")}</span>
        <span class="ev-op">${esc(ev.operation||"-")}</span>
        ${ev.iteration?`<span class="ev-badge">iter ${ev.iteration}</span>`:""}
      </div>
      <div class="ev-stats">
        <span>${fmtMs(ev.latency_ms)}</span>
        <span class="cost">${fmtCost(ev.estimated_cost_usd)}</span>
        <span>${fmtTokens(ev.input_tokens)} in / ${fmtTokens(ev.output_tokens)} out</span>
        ${isErr?`<span class="err">${esc(ev.error_category||"error")}</span>`:""}
      </div>
      <div class="latency-bar"><div class="fill" style="width:${latPct}%"></div></div>
      ${errHTML}${detailsHTML}
    </div>`;
  }

  app.innerHTML=`
    <div class="back-btn" id="back-btn">\u2190 Back to runs</div>
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px">
      <h2 style="font-size:18px">Run <span class="mono">${esc((s.run_id||"").slice(0,12))}</span></h2>
      <span class="mode-badge ${esc(s.mode||"test")}">${esc(s.mode||"-")}</span>
      <span style="color:var(--text3);font-size:13px">${fmtTime(s.started_at)}</span>
    </div>
    <div class="cards">
      <div class="card"><div class="label">Duration</div><div class="value">${fmtMs(s.total_latency_ms)}</div></div>
      <div class="card"><div class="label">Calls</div><div class="value">${s.total_calls||0}</div></div>
      <div class="card"><div class="label">Cost</div><div class="value cost">${fmtCost(s.total_cost_usd)}</div></div>
      <div class="card"><div class="label">Tokens In</div><div class="value">${fmtTokens(s.total_input_tokens)}</div></div>
      <div class="card"><div class="label">Tokens Out</div><div class="value">${fmtTokens(s.total_output_tokens)}</div></div>
      <div class="card"><div class="label">Errors</div><div class="value ${s.total_errors?"error":"success"}">${s.total_errors||0}</div></div>
    </div>
    ${providerHTML?`<div class="chart-section"><h3>Provider Breakdown</h3><div class="provider-bars">${providerHTML}</div></div>`:""}
    <div class="chart-section">
      <h3>Event Timeline (${events.length} events)</h3>
      <div class="timeline">${evHTML||'<div class="empty">No events</div>'}</div>
    </div>
  `;

  $("back-btn").addEventListener("click",()=>{location.hash="#/runs"});
}

// ─── Router ───
function route(){
  const hash=location.hash||"#/overview";
  const parts=hash.replace("#/","").split("/");
  if(parts[0]==="runs"&&parts[1]){
    renderRunDetail(parts[1]);
  }else if(parts[0]==="runs"){
    renderRuns();
  }else{
    renderOverview();
  }
}

window.addEventListener("hashchange",route);
route();
})();
</script>
</body>
</html>"""
