"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { Activity, Atom, BookOpen, Bot, ChevronDown, CircleHelp, Database, FileSearch, FlaskConical, Globe2, Layers, Map as MapIcon, Moon, Network, Newspaper, Plus, Search, Send, Settings2, Share2, Sun, Workflow, PanelLeftClose, PanelLeftOpen, Split, X, ExternalLink, Sparkles, Bookmark, Download, Filter, Menu } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

const minerals=["Antimony","Beryllium","Bismuth","Cobalt","Copper","Gallium","Germanium","Graphite","Hafnium","Indium","Lithium","Molybdenum","Niobium","Nickel","PGE","Phosphorous","Potash","REE","Rhenium","Silicon","Strontium","Tantalum","Tellurium","Tin","Titanium","Tungsten","Vanadium","Zirconium","Selenium","Cadmium"];
const nav=[["Chat workspace",Bot],["Institute network",Network],["Technology gaps",Workflow],["Citations helper",BookOpen],["News centre",Newspaper],["India deposits",MapIcon],["Patent explorer",FileSearch],["Research library",Database],["Technology radar",Activity]];
const initialChats=["Lithium extraction in India","Rare earth beneficiation methods","Graphite processing patents","Critical mineral policy brief","Tailings recovery technologies"];
const counts=[{name:"Lithium",papers:184,patents:42},{name:"REE",papers:161,patents:35},{name:"Graphite",papers:143,patents:31},{name:"Cobalt",papers:118,patents:29},{name:"Nickel",papers:105,patents:24},{name:"Titanium",papers:94,patents:21},{name:"Copper",papers:89,patents:19},{name:"Tungsten",papers:61,patents:13}];
const sources=[["IP India / InPASS","Indian patent applications and grants","Official patent search portal","https://iprsearch.ipindia.gov.in/publicsearch"],["OpenAlex","Scholarly works and institution metadata","API; apply India affiliation and author filters","https://docs.openalex.org/"],["Crossref","DOI and publication metadata","API; affiliation/author fields can be incomplete","https://api.crossref.org/"],["JNARDDC","Aluminium and mineral processing R&D","Official institutional source","https://jnarddc.gov.in/default.aspx"],["GSI","Geological surveys and mineral occurrence information","Official government source","https://www.gsi.gov.in/"],["Ministry of Mines","Critical mineral policy, auctions and reports","Official government source","https://mines.gov.in/"],["Manthan","Innovation and challenge ecosystem","Official platform; inspect access terms","https://manthan.gov.in/home"]];
const gaps=["Limited pilot-to-commercial scale-up evidence for selective extraction routes","Insufficient techno-economic comparisons across Indian ore grades","Need for impurity-tolerant beneficiation and separation flowsheets","Limited water, reagent and energy intensity benchmarking","Gaps in tailings, mine-waste and low-grade resource recovery","Need for indigenous equipment, sensors and process-control validation","Insufficient lifecycle assessment and residue-management evidence"];
const news=[["National Critical Minerals Mission","Government programme to strengthen domestic exploration, processing, recycling and supply-chain resilience.","Policy • Ministry of Mines"],["Critical mineral block auctions","Auction and exploration updates shape the domestic project pipeline.","Policy • Government"],["JNARDDC research programmes","Track applied mineral processing, residue utilisation and process technology developments.","Research • Institute"],["Mining equipment innovation","Monitor indigenous automation, electrification, sorting, drilling and haulage systems.","Technology • Industry"]];
export default function Home(){
 const [dark,setDark]=useState(false),[active,setActive]=useState("Chat workspace"),[chat,setChat]=useState(initialChats),[query,setQuery]=useState(""),[messages,setMessages]=useState([{role:"assistant",text:"Welcome to AeK. I can help you discover Indian patents, research publications, institutions, mineral occurrences and technology gaps. Ask a question or open a research tool."}]),[split,setSplit]=useState(false),[second,setSecond]=useState("Technology gaps"),[search,setSearch]=useState(""),[busy,setBusy]=useState(false),[collapsed,setCollapsed]=useState(false),[integrationStatus,setIntegrationStatus]=useState("Checking services…");
 const filtered=useMemo(()=>minerals.filter(m=>m.toLowerCase().includes(search.toLowerCase())),[search]);
 useEffect(()=>{fetch(`${API}/integrations`).then(r=>r.ok?r.json():Promise.reject()).then(d=>{const q=d.integrations?.ollama?.status;setIntegrationStatus(q==="connected"?"QWEN CONNECTED":q==="model_not_pulled"?"OLLAMA MODEL NOT FOUND":"QWEN OFFLINE")}).catch(()=>setIntegrationStatus("BACKEND OFFLINE"))},[]);
 async function send(){if(!query.trim())return;const q=query;setMessages(v=>[...v,{role:"user",text:q}]);setQuery("");setBusy(true);try{const r=await fetch(`${API}/chat`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:q,history:messages.slice(-8).map((m:any)=>({role:m.role==="assistant"?"assistant":"user",content:m.text}))})});const d=await r.json();if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail||"Research assistant unavailable"));setMessages(v=>[...v,{role:"assistant",text:d.answer||"No response returned."}]);}catch(e:any){setMessages(v=>[...v,{role:"assistant",text:`Research assistant unavailable: ${e.message||"Could not reach FastAPI/Ollama."}\n\nCheck /integrations on the research backend. Your previous messages are preserved.`}]);}finally{setBusy(false)}}
 function toolContent(tool:string){if(tool==="Technology gaps")return <Gaps/>;if(tool==="Institute network")return <NetworkView/>;if(tool==="Citations helper")return <Citation/>;if(tool==="News centre")return <News/>;if(tool==="India deposits")return <Deposits/>;if(tool==="Patent explorer")return <Patent/>;if(tool==="Research library")return <Research/>;if(tool==="Technology radar")return <Radar/>;return <Chat messages={messages} query={query} setQuery={setQuery} send={send} busy={busy}/>;}
 return <main className={dark?"app dark":"app"}>
 {!collapsed&&<aside className="sidebar"><div className="brand"><div className="brandmark">A</div><span>AeK</span><small>RESEARCH INTELLIGENCE</small></div><button className="newchat" onClick={()=>{setActive("Chat workspace");setMessages([{role:"assistant",text:"New research session. What are you investigating?"}])}}><Plus size={18}/> New research chat</button><div className="side-label">WORKSPACE TOOLS</div><nav>{nav.map(([n,I]:any)=><button key={n} className={active===n?"navitem active":"navitem"} onClick={()=>setActive(n)}><I size={17}/>{n}</button>)}</nav><div className="side-label recent">RECENT RESEARCH</div>{chat.map((c,i)=><button className="history" key={i} onClick={()=>{setActive("Chat workspace");setMessages([{role:"assistant",text:"Continuing research thread: "+c}])}}><span className="historydot"/>{c}</button>)}<div className="sidebar-bottom"><div className="status"><span/> Research sources configured</div><div className="profile"><div className="avatar">R</div><div><b>Research workspace</b><small>Qwen • India corpus</small></div><ChevronDown size={16}/></div></div></aside>}
 <section className="main"><header className="topbar"><div className="top-left"><button className="iconbtn" onClick={()=>setCollapsed(!collapsed)}>{collapsed?<PanelLeftOpen/>:<PanelLeftClose/>}</button><div><div className="crumb">AeK <span>/</span> {active}</div><div className="top-sub">Indian Critical Minerals Intelligence</div></div></div><div className="top-actions"><span className="source-pill"><i/> {integrationStatus} · INDIA SOURCES</span><button className="toolbtn" onClick={()=>setSplit(!split)}><Split size={16}/> {split?"Exit split":"Split screen"}</button><button className="iconbtn" title="Share"><Share2 size={17}/></button><button className="iconbtn" title="Settings"><Settings2 size={17}/></button><button className="iconbtn" onClick={()=>setDark(!dark)} title="Theme">{dark?<Sun size={17}/>:<Moon size={17}/>}</button></div></header>
 <div className="workspace"><div className="workspace-head"><div><div className="eyebrow">RESEARCH WORKSPACE / 01</div><h1>{active}</h1><p>Discover, connect and analyse India's critical minerals knowledge base.</p></div><div className="head-actions"><button className="subtle"><Filter size={15}/> Filters</button><button className="subtle"><Download size={15}/> Export</button></div></div>
 {split?<div className="split-layout"><div className="pane"><div className="pane-head">{active}<button onClick={()=>setSplit(false)}><X size={15}/></button></div>{toolContent(active)}</div><div className="pane"><div className="pane-head"><select value={second} onChange={e=>setSecond(e.target.value)}>{nav.map(([n]:any)=><option key={n}>{n}</option>)}</select><button onClick={()=>setSplit(false)}><X size={15}/></button></div>{toolContent(second)}</div></div>:<div className="content">{toolContent(active)}</div>}
 <footer><span>AeK Research Intelligence</span><span>Prototype data is illustrative • verify source records before policy or publication use</span></footer></div></section></main>
}
function Chat({messages,query,setQuery,send,busy}:any){return <div className="chat-shell"><div className="chat-messages">{messages.map((m:any,i:number)=><div className={"message "+m.role} key={i}><div className="msg-avatar">{m.role==="assistant"?"A":"R"}</div><div className="bubble"><div className="msg-role">{m.role==="assistant"?"AeK RESEARCH ASSISTANT":"YOU"}</div>{m.text}{m.role==="assistant"&&i>0&&<div className="answer-tools"><button><Bookmark size={13}/> Save</button><button><Share2 size={13}/> Share</button></div>}</div></div>)}{busy&&<div className="typing">AeK is searching the research corpus…</div>}</div><div className="suggestions"><button>Indian lithium extraction technologies</button><button>Find patents on rare-earth separation</button><button>Research gaps in graphite beneficiation</button></div><div className="composer"><textarea value={query} onChange={e=>setQuery(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}}} placeholder="Ask about Indian patents, papers, deposits or technologies…"/><button className="send" onClick={send} disabled={busy}><Send size={17}/></button></div><div className="disclaimer">AI-generated synthesis. Check linked primary sources before citing or making decisions.</div></div>}
const API = process.env.NEXT_PUBLIC_AEK_API || "http://localhost:8000";

function Gaps(){
 const [selected,setSelected]=useState<string[]>(["Lithium","Graphite","Cobalt"]);
 const [gapMineral,setGapMineral]=useState("Lithium");
 const [counts,setCounts]=useState<any[]>([]);
 const [evidence,setEvidence]=useState<any>(null);
 const [gapBrief,setGapBrief]=useState("");
 const [loading,setLoading]=useState(false);
 const [gapLoading,setGapLoading]=useState(false);
 const [search,setSearch]=useState("");
 const [pubFull,setPubFull]=useState(false),[patFull,setPatFull]=useState(false);
 const visible=minerals.filter(m=>m.toLowerCase().includes(search.toLowerCase()));
 useEffect(()=>{if(!selected.length){setCounts([]);return;}let cancelled=false;setLoading(true);
  fetch(`${API}/mineral-activity?minerals=${encodeURIComponent(selected.join(","))}`)
   .then(r=>r.ok?r.json():Promise.reject()).then(d=>{if(!cancelled)setCounts(d.results||[])})
   .catch(()=>{if(!cancelled)setCounts([])}).finally(()=>{if(!cancelled)setLoading(false)});
  return()=>{cancelled=true};
 },[selected]);
 useEffect(()=>{let cancelled=false;setGapLoading(true);setEvidence(null);setGapBrief("");
  fetch(`${API}/gap-evidence?mineral=${encodeURIComponent(gapMineral)}`)
   .then(r=>r.ok?r.json():Promise.reject()).then(async d=>{
    if(cancelled)return;setEvidence(d);
    const compact=(d.evidence||[]).slice(0,18).map((x:any)=>`${x.year||"n.d."}: ${x.title} | Topics: ${(x.topics||[]).join(", ")} | DOI: ${x.doi||"not indexed"}`).join("\n");
    if(!compact){setGapBrief("No matching Indian-affiliated records were returned. Broaden the search or inspect other repositories.");return;}
    try{const rr=await fetch(`${API}/chat`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({retrieve:false,message:`Analyse these retrieved India-affiliated publication records about ${gapMineral}. Identify cautious candidate research questions or possible evidence gaps, not definitive gaps. Do not invent facts. State that abstracts/full texts and Indian patents must be reviewed. Give 4-6 concise bullets and explain the evidence limitation.\n\n${compact}`})});const jd=await rr.json();if(!cancelled)setGapBrief(jd.answer||"Could not generate a gap brief.");}
    catch{if(!cancelled)setGapBrief("Could not reach local Qwen. The retrieved publication topics are shown below for manual review.");}
   }).catch(()=>{if(!cancelled)setGapBrief("Could not retrieve OpenAlex evidence. Ensure the FastAPI research backend is running.");})
   .finally(()=>{if(!cancelled)setGapLoading(false)});
  return()=>{cancelled=true};
 },[gapMineral]);
 function toggle(m:string){setSelected(v=>v.includes(m)?v.filter(x=>x!==m):v.length<8?[...v,m]:v)}
 return <div className="gaps-layout">
  <section className="panel activity-panel">
   <div className="panel-title"><div><h3>Research activity by mineral</h3><p>India-affiliated publication counts • patent counts appear only when a verified patent corpus is connected</p></div><span className="tag">{selected.length} selected</span></div>
   <input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search minerals…"/>
   <div className="mineral-chips">{visible.map(m=><button key={m} className={selected.includes(m)?"chosen":""} onClick={()=>toggle(m)}>{selected.includes(m)?"✓ ":""}{m}</button>)}</div>
   {loading?<div className="loading-state">Fetching mineral-specific India-affiliated counts…</div>:selected.length===0?<div className="empty-state">Select minerals to compare their activity.</div>:<>
    <div className={`chart-block ${pubFull?"chart-fullscreen":""}`}>
     <div className="chart-heading"><b>Research paper count</b><button className="chart-expand" onClick={()=>setPubFull(!pubFull)}>{pubFull?"Exit full screen":"⛶ Full screen"}</button></div>
     <ResponsiveContainer width="100%" height={pubFull?windowHeight():300}><BarChart data={counts} margin={{top:18,right:18,left:8,bottom:20}}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="mineral" interval={0} angle={-22} textAnchor="end" height={65}/><YAxis allowDecimals={false} scale="sqrt" domain={[0,"auto"]}/><Tooltip formatter={(v:any)=>[Number(v).toLocaleString(),"India-affiliated works"]}/><Bar dataKey="publications" name="Research papers" fill="#247d68" radius={[5,5,0,0]} minPointSize={2}/></BarChart></ResponsiveContainer>
     <div className="chart-note">Counts use an exact mineral term in OpenAlex title/abstract search with India-affiliated institutions. √ scale makes smaller counts visible; read exact values in the tooltip.</div>
    </div>
    <div className={`chart-block patent-chart ${patFull?"chart-fullscreen":""}`}>
     <div className="chart-heading"><b>Indian patent count</b><button className="chart-expand" onClick={()=>setPatFull(!patFull)}>{patFull?"Exit full screen":"⛶ Full screen"}</button></div>
     <ResponsiveContainer width="100%" height={patFull?windowHeight():240}><BarChart data={counts} margin={{top:18,right:18,left:8,bottom:20}}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="mineral" interval={0} angle={-22} textAnchor="end" height={65}/><YAxis allowDecimals={false}/><Tooltip/><Bar dataKey="patents" name="Verified Indian patent records" fill="#8bb8aa" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer>
     <div className="patent-unavailable"><Database size={15}/> Patent count unavailable — connect an authorised IP India / verified Indian patent corpus. No zero or estimated counts are substituted.</div>
    </div>
   </>}
  </section>
  <section className="panel gap-panel">
   <div className="panel-title"><div><h3>Potential research topics & gaps</h3><p>Single-mineral evidence review • local Qwen analysis</p></div><Sparkles color="#26866f"/></div>
   <label className="field-label">Analyse one mineral</label>
   <select className="mineral-select-full" value={gapMineral} onChange={e=>setGapMineral(e.target.value)}>{minerals.map(m=><option key={m}>{m}</option>)}</select>
   <div className="notice">Candidate research directions are hypotheses, not confirmed gaps. Review full texts, patent claims, pilot projects and industrial evidence.</div>
   {gapLoading?<div className="loading-state">Retrieving Indian publications and asking local Qwen to analyse evidence…</div>:<div className="gap-brief">{gapBrief||"Select a mineral to begin evidence retrieval."}</div>}
   {evidence?.topic_distribution?.length>0&&<div className="evidence-topics"><b>Most frequent indexed topics</b>{evidence.topic_distribution.slice(0,8).map((t:any)=><div className="topic-row" key={t.topic}><span>{t.topic}</span><b>{t.works}</b></div>)}</div>}
   {evidence?.evidence?.length>0&&<details className="evidence-details"><summary>View retrieved publication evidence ({evidence.evidence.length})</summary>{evidence.evidence.slice(0,12).map((x:any,i:number)=><div className="evidence-item" key={i}><b>{x.title}</b><small>{x.year||"Year not indexed"} • {x.doi||"DOI unavailable"}</small>{x.doi&&<a href={x.doi} target="_blank" rel="noreferrer">Open DOI ↗</a>}</div>)}</details>}
   <div className="chart-note">{evidence?.matched_works??"—"} matching records reported by OpenAlex. Verify affiliation and relevance before citing.</div>
  </section>
 </div>
}
function windowHeight(){return typeof window==="undefined"?650:Math.max(520,window.innerHeight-150)}
function NetworkView(){
 const [term,setTerm]=useState("lithium extraction techniques"),[query,setQuery]=useState("lithium extraction techniques");
 const [data,setData]=useState<any>(null),[loading,setLoading]=useState(false),[error,setError]=useState("");
 const [selected,setSelected]=useState<any>(null),[graphFull,setGraphFull]=useState(false),[fullWindow,setFullWindow]=useState<string|null>(null),[zoom,setZoom]=useState(1);
 const [positions,setPositions]=useState<any[]>([]);const dragId=useRef<string|null>(null);const svgRef=useRef<SVGSVGElement|null>(null);
 async function searchNetwork(e?:any){e?.preventDefault();if(!term.trim())return;setLoading(true);setError("");setSelected(null);setQuery(term);
  try{const r=await fetch(`${API}/institute-network?q=${encodeURIComponent(term)}&per_page=100`);const d=await r.json();if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail||"OpenAlex request failed"));setData(d);if(!d.nodes?.length)setError("No Indian-affiliated institutions were found for this query. Try broader keywords.");}
  catch(e:any){setError(e.message||"Could not fetch the institute network. Check the FastAPI backend and OpenAlex status.");}
  finally{setLoading(false)}
 }
 useEffect(()=>{searchNetwork()},[]);
 const nodes=data?.nodes||[];

 const makeLayout=(items:any[],edges:any[])=>{
  // Deterministic community layout: topic clusters occupy separate regions;
  // nodes are packed in rings around their cluster centre, then collision-resolved.
  const W=1000,H=700, pad=34;
  const groups=new Map<string,any[]>();
  for(const n of items){
   const key=n.cluster||n.topics?.[0]||"Other research";
   if(!groups.has(key))groups.set(key,[]);
   groups.get(key)!.push(n);
  }
  const ordered=[...groups.entries()].sort((a,b)=>b[1].length-a[1].length);
  const slots=[
   [180,170],[500,155],[820,170],
   [180,520],[500,535],[820,520],
   [340,345],[660,345],[500,350]
  ];
  const pts:any[]=[];
  ordered.forEach(([cluster,members],gi)=>{
   const [cx,cy]=slots[gi%slots.length];
   const sorted=[...members].sort((a,b)=>(b.works||0)-(a.works||0));
   sorted.forEach((n,idx)=>{
    const ring=Math.floor(Math.sqrt(idx));
    const ringStart=ring*ring;
    const count=Math.max(1,2*ring+1);
    const angle=(idx-ringStart)/count*Math.PI*2+gi*.47;
    const radius=ring===0?0:27+ring*27;
    pts.push({id:n.id,x:cx+Math.cos(angle)*radius,y:cy+Math.sin(angle)*radius,cluster,clusterIndex:gi});
   });
  });
  const index=new Map<string,number>(pts.map((p:any,i:number)=>[p.id,i] as [string,number]));
  const links=edges.filter((e:any)=>index.has(e.source)&&index.has(e.target));
  // Gentle repulsion plus collision constraint; edge attraction is intentionally weak
  // so graph topology does not collapse distinct institutions into one point.
  for(let k=0;k<220;k++){
   const forces=pts.map(()=>({x:0,y:0}));
   for(let i=0;i<pts.length;i++)for(let j=i+1;j<pts.length;j++){
    const dx=pts[i].x-pts[j].x,dy=pts[i].y-pts[j].y;
    const dist=Math.max(0.01,Math.hypot(dx,dy));
    if(dist<42){
     const f=(42-dist)*.075;
     forces[i].x+=(dx/dist)*f;forces[i].y+=(dy/dist)*f;
     forces[j].x-=(dx/dist)*f;forces[j].y-=(dy/dist)*f;
    }
   }
   for(const e of links){
    const ai=index.get(e.source) as number,bi=index.get(e.target) as number;
    const a=pts[ai],b=pts[bi],dx=b.x-a.x,dy=b.y-a.y,dist=Math.max(1,Math.hypot(dx,dy));
    if(a.clusterIndex===b.clusterIndex&&dist>90){
     const f=(dist-90)*.0008;
     forces[ai].x+=dx*f;forces[ai].y+=dy*f;
     forces[bi].x-=dx*f;forces[bi].y-=dy*f;
    }
   }
   pts.forEach((p:any,i:number)=>{
    p.x=Math.max(pad,Math.min(W-pad,p.x+forces[i].x));
    p.y=Math.max(pad,Math.min(H-pad,p.y+forces[i].y));
   });
  }
  return pts;
 };

 useEffect(()=>{
  if(nodes.length){setPositions(makeLayout(nodes,data?.edges||[]));}
  else{setPositions([]);}
  setZoom(1);
 },[data]);

 const posById=new Map(positions.map((n:any)=>[n.id,n]));const nodeById=new Map(nodes.map((n:any)=>[n.id,n]));const edges=(data?.edges||[]).filter((e:any)=>posById.has(e.source)&&posById.has(e.target));
 const palette=["#168fbe","#ed7d24","#2463d8","#f0b51b","#9b59d0","#e34d83","#168c8b","#6f9b3d","#8b6cba"];
 function nodeColor(p:any){const n=nodeById.get(p.id);const seed=String(n?.cluster||n?.name||p.id).split("").reduce((a:number,c:string)=>a+c.charCodeAt(0),0);return palette[seed%palette.length]}
 function pointerMove(e:any){if(!dragId.current||!svgRef.current)return;const rect=svgRef.current.getBoundingClientRect();const sx=(e.clientX-rect.left)/rect.width*1000,sy=(e.clientY-rect.top)/rect.height*700;const x=500+(sx-500)/zoom,y=350+(sy-350)/zoom;setPositions((prev:any[])=>prev.map(p=>p.id===dragId.current?{...p,x:Math.max(24,Math.min(976,x)),y:Math.max(24,Math.min(676,y))}:p));}
 function resetLayout(){setPositions(makeLayout(nodes,data?.edges||[]));setZoom(1)}
 const exploreClass=fullWindow==="explore"?"floating-info-window fullscreen-info":"floating-info-window";const instituteClass=fullWindow==="institute"?"floating-info-window fullscreen-info":"floating-info-window";
 return <>
  <style jsx global>{`
    @media (max-width: 980px) {
      .network-layout { grid-template-columns:minmax(0,1fr) !important; height:auto !important; min-height:0 !important; }
      .network-info-stack { grid-template-rows:minmax(280px,1fr) minmax(320px,1fr) !important; min-height:680px; }
    }
    @media (max-width: 600px) {
      .network-info-stack { grid-template-rows:minmax(260px,1fr) minmax(300px,1fr) !important; min-height:620px; }
    }
   `}</style>
  <div className={`network-layout ${graphFull?"network-expanded":""}`} style={{
    display:"grid", gridTemplateColumns:"minmax(0,1.8fr) minmax(320px,1fr)",
    gap:16, alignItems:"stretch", height:"calc(100vh - 210px)", minHeight:680, position:"relative"
  }}>
  <section className="panel network-panel" style={{minWidth:0,minHeight:0,display:"flex",flexDirection:"column",overflow:"hidden"}}>
   <div className="panel-title"><div><h3>Indian institute & publication network</h3><p>Topic communities are spatially separated • drag nodes • scroll or use +/- to zoom</p></div><span className="tag">LIVE GRAPH</span></div>
   <form className="network-search" onSubmit={searchNetwork}><Search size={17}/><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="Search e.g. lithium extraction techniques"/><button className="primary" type="submit" disabled={loading}>{loading?"Searching…":"Explore graph"}</button></form>
   <div className="graph-toolbar"><button onClick={resetLayout}>↻ Arrange nodes</button><button onClick={()=>setZoom(z=>Math.max(.55,z-.15))}>− Zoom</button><button onClick={()=>setZoom(z=>Math.min(2.8,z+.15))}>+ Zoom</button><button onClick={()=>setZoom(1)}>Reset zoom</button><button onClick={()=>setGraphFull(!graphFull)}>{graphFull?"⤢ Exit graph full screen":"⛶ Graph full screen"}</button><span>Zoom {Math.round(zoom*100)}% • drag to reposition</span></div>
   <div className="graph-canvas" style={{flex:"1 1 auto",minHeight:320,overflow:"hidden"}}>
    {loading?<div className="loading-state">Searching Indian publications and building similarity graph…</div>:nodes.length>0?<svg ref={svgRef} viewBox="0 0 1000 700" role="img" aria-label="Zoomable draggable institute similarity graph" onWheel={e=>{e.preventDefault();setZoom(z=>Math.max(.55,Math.min(2.8,z+(e.deltaY<0?.08:-.08))))}} onPointerMove={pointerMove} onPointerUp={()=>{dragId.current=null}} onPointerLeave={()=>{dragId.current=null}}>
      <g transform={`translate(500 350) scale(${zoom}) translate(-500 -350)`}>
       {edges.map((e:any,i:number)=>{const a:any=posById.get(e.source),b:any=posById.get(e.target);return <g key={i}><line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#6da997" strokeWidth={.8+e.similarity*2.3} opacity={.16+e.similarity*.55}/><title>{e.shared_topics?.join(", ")||"Shared OpenAlex topics"} • similarity {e.similarity}</title></g>})}
       {positions.map((p:any)=>(<g key={p.id} onPointerDown={(e:any)=>{e.preventDefault();dragId.current=p.id;setSelected(nodeById.get(p.id));e.currentTarget.setPointerCapture?.(e.pointerId)}} style={{cursor:dragId.current===p.id?"grabbing":"grab"}}><circle cx={p.x} cy={p.y} r={selected?.id===p.id?16:12} fill={nodeColor(p)} stroke={selected?.id===p.id?"#172b26":"#fff"} strokeWidth="2"/>{selected?.id===p.id&&<text x={p.x} y={p.y-20} textAnchor="middle" fontSize="13" fontWeight="700" fill="currentColor">{(selected.name||"").length>34?selected.name.slice(0,32)+"…":selected.name}</text>}<title>{nodeById.get(p.id)?.name} • {nodeById.get(p.id)?.works} matched works</title></g>))}
      </g>
     </svg>:<div className="empty-state">{error||"Search a research topic to build the graph."}</div>}
   </div>
   <div className="graph-legend graph-color-legend">{(data?.clusters||[]).slice(0,8).map((g:any,i:number)=><span key={g.topic}><i style={{background:palette[String(g.topic).split("").reduce((a:number,c:string)=>a+c.charCodeAt(0),0)%palette.length]}}/> {g.topic}</span>)}<span className="edge-key"/> Similarity edge</div>
   <div className="chart-note">Search: “{query}” • {data?.total_works??0} matching works in OpenAlex • {data?.works_scanned??0} works sampled • {nodes.length} institutions shown • {edges.length} similarity links. Coloured clusters represent dominant research-topic groups; select a node to inspect.</div>
  </section>
  <aside className="network-info-stack" style={{display:"grid",gridTemplateRows:"minmax(0,1.15fr) minmax(0,1fr)",gap:12,minWidth:0,minHeight:0,overflow:"hidden"}}>
   <section className={exploreClass} style={fullWindow==="explore"
      ? {position:"fixed",inset:18,zIndex:1000,display:"flex",flexDirection:"column",minHeight:0,overflow:"hidden",background:"var(--panel, #fff)",boxShadow:"0 18px 60px rgba(0,0,0,.28)",borderRadius:14}
      : {display:"flex",flexDirection:"column",minHeight:0,minWidth:0,overflow:"hidden",position:"relative"}}>
    <div className="floating-window-head" style={{flex:"0 0 auto"}}><div><h3>Explore connections</h3><p>Top institutions and network neighbours</p></div><button className="chart-expand" onClick={()=>setFullWindow(fullWindow==="explore"?null:"explore")}>{fullWindow==="explore"?"Exit full screen":"⛶ Full screen"}</button></div>
    <div className="floating-window-scroll" style={{flex:"1 1 auto",minHeight:0,overflowY:"auto",overscrollBehavior:"contain"}}><p className="muted">Select an institution to inspect its matched work records. Edges represent Jaccard overlap of OpenAlex topic labels.</p>
     {nodes.length?nodes.slice(0,35).map((n:any)=><button className={`institution-row ${selected?.id===n.id?"institution-selected":""}`} key={n.id} onClick={()=>setSelected(n)}><span><i className="node-mini" style={{background:nodeColor({id:n.id})}}/>{n.name}</span><small>{n.works} works</small></button>):<div className="empty-state">{loading?"Loading institutions…":error||"Search a topic to discover institutions."}</div>}
    </div>
   </section>
   <section className={instituteClass} style={fullWindow==="institute"
      ? {position:"fixed",inset:18,zIndex:1000,display:"flex",flexDirection:"column",minHeight:0,overflow:"hidden",background:"var(--panel, #fff)",boxShadow:"0 18px 60px rgba(0,0,0,.28)",borderRadius:14}
      : {display:"flex",flexDirection:"column",minHeight:0,minWidth:0,overflow:"hidden",position:"relative"}}>
    <div className="floating-window-head" style={{flex:"0 0 auto"}}><div><h3>Institute information</h3><p>Selected institution • publications & topics</p></div><button className="chart-expand" onClick={()=>setFullWindow(fullWindow==="institute"?null:"institute")}>{fullWindow==="institute"?"Exit full screen":"⛶ Full screen"}</button></div>
    <div className="floating-window-scroll" style={{flex:"1 1 auto",minHeight:0,overflowY:"auto",overscrollBehavior:"contain"}}>
      {selected?<><div className="selected-institute"><b>{selected.name}</b><small>{selected.type||"Institution"} • {selected.works} matched works</small></div><b className="subheading">Research topics</b><div className="topic-chips">{(selected.topics||[]).slice(0,25).map((t:string)=><span key={t}>{t}</span>)}</div><b className="subheading">Example publications</b>{(selected.examples||[]).map((w:any,i:number)=><div className="evidence-item" key={`${w.title}-${i}`}><b>{w.title}</b><small>{w.year||"Year unavailable"}</small>{w.doi&&<a href={w.doi} target="_blank" rel="noreferrer">Open DOI ↗</a>}</div>)}<button className="subtle" onClick={()=>setSelected(null)}>Clear selection</button></>:<div className="empty-state">Select a node or institution from Explore connections to view its research profile.</div>}
    </div>
   </section>
  </aside>
 </div>
 </>
}

function Citation(){
 const [abstract,setAbstract]=useState("");
 const [items,setItems]=useState<any[]>([]);
 const [globalItems,setGlobalItems]=useState<any[]>([]);
 const [loading,setLoading]=useState(false);
 const [error,setError]=useState("");
 const [providers,setProviders]=useState<any>({});
 const [notice,setNotice]=useState("");
 async function discover(e?:any){
  e?.preventDefault();
  if(abstract.trim().length<3)return;
  setLoading(true);setError("");setNotice("");setProviders({});
  try{
   const r=await fetch(`${API}/citation-discovery?q=${encodeURIComponent(abstract.trim())}&rows=20`);
   const d=await r.json();
   setItems(d.india_affiliated||[]);
   setGlobalItems(d.crossref_unverified||[]);
   setProviders(d.providers||{});
   setNotice(d.notice||"");
   if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail||"Citation service failed"));
   if(!(d.india_affiliated||[]).length&&!(d.crossref_unverified||[]).length)
    setError("Neither OpenAlex nor Crossref returned references. Check the provider status below and the backend logs.");
  }catch(err:any){
   setError(err.message||"Could not reach the citation API. Confirm the frontend is using the current backend.");
  }finally{setLoading(false)}
 }
 function bibtex(x:any){
  const key=(x.doi||x.title||"aek").replace(/[^a-z0-9]/gi,"").slice(-18)||"aekref";
  const author=(x.authors||[]).filter(Boolean).join(" and ");
  return `@article{${key},\n  title={${x.title||""}},\n  author={${author}},\n  year={${x.year||""}},\n  doi={${x.doi||""}}\n}`;
 }
 async function copyBib(x:any){
  const text=bibtex(x);
  try{await navigator.clipboard.writeText(text);setNotice("BibTeX copied to clipboard.");}
  catch{setNotice("Clipboard access was blocked by the browser. Select and copy the BibTeX manually.");}
 }
 const providerLabel=(name:string)=>providers[name]?.status==="ok"?"Connected":providers[name]?.message||"Not queried";
 return <div className="citation-layout">
  <section className="panel">
   <h3>Abstract to reference discovery</h3>
   <p className="muted">Paste an abstract, research question or keywords. OpenAlex and Crossref are queried independently so one provider can still return results if the other is unavailable.</p>
   <form onSubmit={discover}>
    <textarea className="largearea" value={abstract} onChange={e=>setAbstract(e.target.value)} placeholder="Paste your abstract or research keywords here…"/>
    <button className="primary" disabled={loading||abstract.trim().length<3}>{loading?"Searching OpenAlex + Crossref…":"Discover citations"} <Search size={15}/></button>
   </form>
   {error&&<div className="notice error-notice">{error}</div>}
   {notice&&<div className="notice">{notice}</div>}
   {(Object.keys(providers).length>0)&&<div className="provider-status">
    <b>Provider diagnostics</b>
    <div><span>OpenAlex</span><strong>{providerLabel("openalex")}</strong></div>
    <div><span>Crossref</span><strong>{providerLabel("crossref")}</strong></div>
   </div>}
  </section>
  <section className="panel citation-results">
   <div className="panel-title"><div><h3>Indian-affiliated candidates</h3><p>OpenAlex • institution country code IN</p></div><span className="tag">{items.length} records</span></div>
   {items.length?items.map((x:any,i:number)=><div className="evidence-item" key={x.doi||i}><b>{x.title}</b><small>{x.year||"Year unavailable"} • {(x.institutions||[]).join(", ")||"Institution unavailable"} • {x.cited_by_count??"—"} citations</small>{x.url&&<a href={x.url} target="_blank" rel="noreferrer">Open source ↗</a>}<button className="copy-citation" onClick={()=>copyBib(x)}>Copy BibTeX</button></div>):<div className="empty-state">{loading?"Searching OpenAlex…":"Submit an abstract or search phrase to discover Indian-affiliated references."}</div>}
   <div className="panel-title global-citations"><div><h3>Additional global candidates</h3><p>Crossref • Indian affiliation not independently verified</p></div><span className="tag">{globalItems.length}</span></div>
   {globalItems.slice(0,20).map((x:any,i:number)=><div className="evidence-item" key={x.doi||i}><b>{x.title}</b><small>{x.year||"Year unavailable"} • {x.container_title||"Crossref metadata"}</small>{x.url&&<a href={x.url} target="_blank" rel="noreferrer">Open record ↗</a>}<button className="copy-citation" onClick={()=>copyBib(x)}>Copy BibTeX</button></div>)}
  </section>
  <section className="panel"><h3>Reference quality checklist</h3>{["Verify DOI, authors, year, journal and full text","Confirm Indian author affiliation from the publication itself","Prefer primary research and official Indian patent records","Check retractions, corrections and duplicate versions","Export only after manual bibliographic verification"].map(x=><div className="checkrow" key={x}>✓ <span>{x}</span></div>)}</section>
 </div>
}

function News(){
 const [term,setTerm]=useState("critical minerals OR lithium OR rare earth OR graphite OR cobalt OR nickel OR mineral processing");
 const [items,setItems]=useState<any[]>([]);const [loading,setLoading]=useState(false);const [error,setError]=useState("");
 async function load(e?:any){e?.preventDefault();setLoading(true);setError("");try{const r=await fetch(`${API}/news?q=${encodeURIComponent(term)}&limit=30`);if(!r.ok)throw new Error();const d=await r.json();setItems(d.articles||[]);if(!d.articles?.length)setError("No matching headlines found. Try a broader search.");}catch{setError("Could not fetch headlines. Ensure the research backend is running and GDELT is reachable.");setItems([])}finally{setLoading(false)}}
 useEffect(()=>{load()},[]);
 return <section className="panel news-list-panel"><div className="panel-title"><div><h3>Critical minerals news</h3><p>Filtered headlines from monitored news sources • newest first</p></div><span className="tag">GDELT LIVE</span></div><form className="network-search" onSubmit={load}><Search size={17}/><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="Filter headlines by mineral, technology or policy…"/><button className="primary" type="submit" disabled={loading}>{loading?"Fetching…":"Refresh news"}</button></form>{loading?<div className="loading-state">Fetching filtered headlines…</div>:error?<div className="empty-state">{error}</div>:<div className="headline-list">{items.map((a:any,i:number)=><article className="headline" key={a.url||i}><div className="headline-main"><a href={a.url} target="_blank" rel="noreferrer">{a.title||"Untitled headline"} <ExternalLink size={13}/></a><small>{a.domain||"News source"}{a.date?" • "+a.date:""}</small></div></article>)}</div>}<div className="chart-note">Headlines are indexed by GDELT, filtered for India-based sources where available. Always read the publisher's original article.</div></section>
}
function IndiaMap(){
 const [geo,setGeo]=useState<any>(null),[error,setError]=useState("");
 const [selectedStates,setSelectedStates]=useState<string[]>([]);
 const [records,setRecords]=useState<any[]>([]);
 const [mapFull,setMapFull]=useState(false);
 const [loadingRecords,setLoadingRecords]=useState(false);
 const [mineral,setMineral]=useState("All critical minerals");
 useEffect(()=>{fetch(`${API}/india/states`).then(r=>r.ok?r.json():Promise.reject()).then(setGeo).catch(()=>setError("Could not load state boundaries. Start the research backend or check geoBoundaries availability."))},[]);
 useEffect(()=>{setLoadingRecords(true);const qs=new URLSearchParams();if(selectedStates.length)qs.set("states",selectedStates.join(","));if(mineral!=="All critical minerals")qs.set("mineral",mineral);
  fetch(`${API}/deposits?${qs.toString()}`).then(r=>r.ok?r.json():Promise.reject()).then(d=>setRecords(d.records||[])).catch(()=>setRecords([])).finally(()=>setLoadingRecords(false));
 },[selectedStates,mineral]);
 const features=geo?.features||[];const allPts:any[]=[];
 function collect(coords:any,depth:number){if(depth===0){if(Array.isArray(coords)&&coords.length>=2&&typeof coords[0]==="number")allPts.push(coords);else if(Array.isArray(coords))coords.forEach((x:any)=>collect(x,0));}else if(Array.isArray(coords))coords.forEach((x:any)=>collect(x,depth-1))}
 features.forEach((f:any)=>{if(f.geometry?.type==="Polygon")collect(f.geometry.coordinates,1);if(f.geometry?.type==="MultiPolygon")collect(f.geometry.coordinates,2)});
 const bounds=allPts.reduce((b,p)=>({minX:Math.min(b.minX,p[0]),maxX:Math.max(b.maxX,p[0]),minY:Math.min(b.minY,p[1]),maxY:Math.max(b.maxY,p[1])}),{minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity});
 const {minX,maxX,minY,maxY}=bounds;
 const project=(p:number[])=>[45+(p[0]-minX)/(maxX-minX)*510,25+(maxY-p[1])/(maxY-minY)*650];
 function ringPath(ring:number[][]){return ring.map((p,i)=>{const [x,y]=project(p);return `${i?"L":"M"}${x.toFixed(1)},${y.toFixed(1)}`}).join(" ")+" Z"}
 function geometryPath(g:any){const polys=g.type==="Polygon"?[g.coordinates]:g.type==="MultiPolygon"?g.coordinates:[];return polys.map((poly:any)=>poly.map((ring:any)=>ringPath(ring)).join(" ")).join(" ")}
 const normal=(x:string)=>x.toLowerCase().replace(/&/g,"and").replace(/[^a-z]/g,"");
 const stateHasRecords=(name:string)=>records.some(r=>normal(r.state)===normal(name));
 function toggleState(name:string){setSelectedStates(v=>v.some(x=>normal(x)===normal(name))?v.filter(x=>normal(x)!==normal(name)):[...v,name])}
 const displayed=records.filter(r=>selectedStates.length===0||selectedStates.some(x=>normal(x)===normal(r.state)));
 return <div className="india-map-layout"><section className={`panel map-panel ${mapFull?"map-fullscreen":""}`}><div className="panel-title"><div><h3>India state & UT mineral occurrence explorer</h3><p>Click multiple states to filter government-reported mineral evidence</p></div><div className="map-actions"><span className="tag">GEOBOUNDARIES ADM1</span><button className="chart-expand" onClick={()=>setMapFull(!mapFull)}>{mapFull?"Exit full screen":"⛶ Full screen"}</button></div></div>
  <div className="deposit-controls"><select className="mineral-select-full" value={mineral} onChange={e=>setMineral(e.target.value)}><option>All critical minerals</option>{minerals.map(m=><option key={m}>{m}</option>)}</select><button className="chart-expand" onClick={()=>setSelectedStates([])}>Clear state selection</button></div>
  {error?<div className="empty-state">{error}</div>:!geo?<div className="loading-state">Loading India state boundaries…</div>:<div className="real-map-wrap"><svg viewBox="0 0 610 700" className="real-india-map" role="img" aria-label="India state and union territory boundaries">{features.map((f:any,i:number)=>{const name=f.properties?.shapeName||f.properties?.shapeISO||`State ${i+1}`;const active=selectedStates.some(x=>normal(x)===normal(name));return <path key={i} d={geometryPath(f.geometry)} fill={active?"#27856f":stateHasRecords(name)?"#9bcdbb":"#d9e9e1"} stroke="#ffffff" strokeWidth="1.1" onClick={()=>toggleState(name)} style={{cursor:"pointer"}}><title>{name}{stateHasRecords(name)?" • government-reported records available":""}</title></path>})}</svg></div>}
  <div className="map-meta">{selectedStates.length?`Selected: ${selectedStates.join(", ")}`:"Select one or more states"} • {displayed.length} evidence records</div>
  <div className="map-legend"><span className="legend-dot active"/> Selected state <span className="legend-dot evidence"/> States with reported mineral evidence</div>
  <p className="muted">State-level fills show reported evidence, not exact deposit coordinates. Exploration targets, occurrences and reported resources are distinguished below.</p>
 </section>
 <section className="panel deposit-results"><div className="panel-title"><div><h3>Reported deposits & exploration blocks</h3><p>Government-published records • select states on the map or use the mineral filter</p></div><span className="tag">{displayed.length} records</span></div>
  {loadingRecords?<div className="loading-state">Loading mineral records…</div>:displayed.length===0?<div className="empty-state">No matching records in the currently integrated government-source dataset. Try another state or mineral.</div>:<div className="deposit-record-list">{displayed.map((r:any,i:number)=><article className="deposit-record" key={`${r.state}-${r.block}-${i}`}><div className="deposit-record-head"><b>{r.block}</b><span>{r.kind}</span></div><div className="deposit-location">{r.district} • {r.state}</div><div className="topic-chips">{r.minerals.map((m:string)=><span key={m}>{m}</span>)}</div><small>{r.stage}{r.detail?` • ${r.detail}`:""}</small><a href={r.source} target="_blank" rel="noreferrer">Open government source ↗</a></article>)}</div>}
  <div className="notice">Important: G3/G4 are exploration stages, not proved reserves. State-level occurrence references do not identify a specific mineable deposit. Exact deposit markers will only be added when source coordinates and coordinate precision are available.</div>
 </section></div>
}
function Deposits(){return <IndiaMap/>}

function Patent(){
 const [term,setTerm]=useState("");
 const [rows,setRows]=useState<any[]>([]);
 const [status,setStatus]=useState<any>(null);
 const [loading,setLoading]=useState(false);
 const [error,setError]=useState("");
 const [searched,setSearched]=useState(false);
 const [syncing,setSyncing]=useState(false);
 const [syncMessage,setSyncMessage]=useState("");
 useEffect(()=>{fetch(`${API}/patents/status`).then(r=>r.json()).then(setStatus).catch(()=>setStatus({status:"unreachable",message:"Could not reach the research backend."}))},[]);
 async function syncOpenAlex(){
  if(term.trim().length<2)return;
  setSyncing(true);setSyncMessage("");
  try{
   const r=await fetch(`${API}/warehouse/openalex/sync?q=${encodeURIComponent(term.trim())}&max_works=200`,{method:"POST"});
   const d=await r.json();if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail||"Warehouse sync failed"));
   setSyncMessage(`Synced ${d.inserted} India-affiliated OpenAlex works to ${d.table}.`);
  }catch(err:any){setSyncMessage(err.message||"Could not sync OpenAlex records to BigQuery.");}
  finally{setSyncing(false);}
 }
 async function run(e?:any){
  e?.preventDefault();if(term.trim().length<2)return;
  setLoading(true);setError("");setSearched(true);
  try{
   const r=await fetch(`${API}/patents/search?q=${encodeURIComponent(term.trim())}&limit=40`);
   const d=await r.json();
   if(!r.ok)throw new Error(typeof d.detail==="string"?d.detail:JSON.stringify(d.detail||"BigQuery patent search failed"));
   setRows(d.results||[]);
  }catch(err:any){setRows([]);setError(err.message||"Could not query the patent dataset.");}
  finally{setLoading(false);}
 }
 return <div className="panel patent-panel">
  <div className="panel-title"><div><h3>Indian patent explorer</h3><p>India-country patent records from the configured Google Patents BigQuery snapshot</p></div><span className="tag">BIGQUERY</span></div>
  <div className={`bq-status ${status?.status==="connected"?"bq-ok":"bq-warn"}`}><b>BigQuery: {status?.status||"checking"}</b><span>{status?.source_table||status?.message||"Checking patent table and credentials…"}</span></div>
  <form className="network-search" onSubmit={run}><Search size={17}/><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="Search Indian patent title, abstract or claims…"/><button className="primary" type="submit" disabled={loading||term.trim().length<2}>{loading?"Searching…":"Search patents"}</button></form>
  <div className="warehouse-actions"><button className="subtle" onClick={syncOpenAlex} disabled={syncing||term.trim().length<2}>{syncing?"Syncing OpenAlex…":"Sync India-affiliated papers to BigQuery"}</button>{syncMessage&&<small>{syncMessage}</small>}</div>
  {error&&<div className="notice error-notice">{error}</div>}
  {searched&&!loading&&!error&&<div className="chart-note">{rows.length} matching records returned. Source: Google Patents public dataset. This is a historical snapshot, not a live IP India register.</div>}
  {loading?<div className="loading-state">Querying India-only patent records in BigQuery…</div>:rows.map((x:any,i:number)=><article className="evidence-item" key={x.publication_number||i}>
   <b>{x.title||x.publication_number||"Patent record"}</b>
   <small>{x.publication_number||"Publication number unavailable"} • {x.country_code||"IN"} • Filed {x.filing_date||"date unavailable"} • Granted {x.grant_date||"not recorded"}</small>
   {x.assignee&&<small>Assignee: {Array.isArray(x.assignee)?x.assignee.map((v:any)=>v.name||v).join(", "):String(x.assignee)}</small>}
   {x.abstract&&<p className="muted">{String(x.abstract).slice(0,420)}{String(x.abstract).length>420?"…":""}</p>}
  </article>)}
  {searched&&!loading&&!error&&!rows.length&&<div className="empty-state">No matching India-country records were returned for this query.</div>}
  <div className="notice">Data quality note: Google Patents public data is a historical bibliographic snapshot. Confirm publication number, legal status, applicant and claims against the official <a href="https://iprsearch.ipindia.gov.in/publicsearch" target="_blank" rel="noreferrer">IP India InPASS portal</a>. No CAPTCHA or access control is bypassed.</div>
 </div>
}

function Research(){
 const [term,setTerm]=useState("critical mineral extraction India");const [rows,setRows]=useState<any[]>([]);const [loading,setLoading]=useState(false);const [error,setError]=useState("");
 async function run(e?:any){e?.preventDefault();if(term.trim().length<2)return;setLoading(true);setError("");try{const r=await fetch(`${API}/works?q=${encodeURIComponent(term)}&per_page=30`);const d=await r.json();if(!r.ok)throw new Error(d.detail||"OpenAlex search failed");setRows(d.results||[])}catch(err:any){setError(err.message||"Could not search OpenAlex")}finally{setLoading(false)}}
 useEffect(()=>{run()},[]);
 return <div className="panel"><div className="panel-title"><div><h3>Indian research library</h3><p>Live OpenAlex search • filtered to works with India-affiliated institutions</p></div><span className="tag">LIVE API</span></div><form className="network-search" onSubmit={run}><Search size={17}/><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="Search mineral, process, author, institute or DOI…"/><button className="primary" disabled={loading}>{loading?"Searching…":"Search"}</button></form>{error&&<div className="notice error-notice">{error}</div>}{loading?<div className="loading-state">Searching OpenAlex…</div>:rows.map((x:any,i:number)=><div className="evidence-item" key={x.id||i}><b>{x.title}</b><small>{x.publication_year||"Year unavailable"} • {x.type||"Work"} • {x.cited_by_count??0} citations</small>{x.doi&&<a href={x.doi} target="_blank" rel="noreferrer">Open DOI ↗</a>}</div>)}<div className="chart-note">OpenAlex total matching works: {rows.length?"results shown below":"—"}. Metadata and affiliations require verification against publisher records.</div></div>
}
function Radar(){return <div className="tool-grid"><section className="panel"><h3>Technology radar</h3><p className="muted">Track technology families across the mineral value chain.</p>{["Exploration: AI geophysics, hyperspectral sensing","Mining: autonomous haulage, electrification, ore sorting","Beneficiation: sensor-based sorting, flotation, gravity separation","Extraction: hydrometallurgy, bioleaching, solvent extraction","Circularity: tailings reprocessing, urban mining, recycling"].map((x,i)=><div className="radar-row"><span>0{i+1}</span>{x}</div>)}</section><section className="panel"><h3>Evidence maturity</h3><div className="maturity"><span>Concept / lab</span><b>Literature evidence</b></div><div className="maturity"><span>Pilot</span><b>Scale-up evidence</b></div><div className="maturity"><span>Commercial</span><b>Operating asset evidence</b></div><p className="muted">Maturity labels must be assigned from cited evidence, not inferred from keyword frequency.</p></section></div>}
