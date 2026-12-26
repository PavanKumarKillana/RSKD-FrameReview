import React, {useCallback, useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
import {rectFromPoints, moveRect, resizeRect} from './geometry.js';

const paths = {
  grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  film:'M3 4h18v16H3z M7 4v16 M17 4v16 M3 9h4 M3 15h4 M17 9h4 M17 15h4',
  upload:'M12 16V3 M7 8l5-5 5 5 M4 16v5h16v-5',
  download:'M12 3v13 M7 11l5 5 5-5 M4 17v4h16v-4',
  box:'M4 4h16v16H4z M2 2h4v4H2z M18 18h4v4h-4z',
  cursor:'M5 3l14 11-7 1-3 6z',
  play:'M8 5l11 7-11 7z', pause:'M8 5v14 M16 5v14',
  prev:'M5 5v14 M18 5l-10 7 10 7z', next:'M19 5v14 M6 5l10 7-10 7z',
  undo:'M9 6l-6 6 6 6 M3 12h11a6 6 0 0 1 6 6',
  trash:'M4 7h16 M9 7V4h6v3 M7 7l1 14h8l1-14 M10 10v8 M14 10v8',
  chevron:'M9 6l6 6-6 6', check:'M4 12l5 5L20 6', clock:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20 M12 6v6l4 3',
  layers:'M2 8l10-5 10 5-10 5z M2 12l10 5 10-5 M2 16l10 5 10-5'
};
function Icon({name, size=18}) {return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]}/></svg>}
async function api(path, opts={}) {
  const r=await fetch('/api'+path, {...opts, headers: opts.body instanceof FormData ? {} : {'Content-Type':'application/json'}});
  if(!r.ok){let e;try{e=await r.json()}catch{};throw Error(typeof e?.detail==='string'?e.detail:'Request failed ('+r.status+')')}
  return r.json();
}
const payload=b=>({frame:b.frame,label:b.label,x:b.x,y:b.y,w:b.w,h:b.h,version:b.version});
const fmt=n=>String(n).padStart(3,'0');
function App(){
 const [videos,setVideos]=useState([]),[vid,setVid]=useState(''),[frame,setFrame]=useState(0);
 const [boxes,setBoxes]=useState([]),[imageKey,setImageKey]=useState(''),[loaded,setLoaded]=useState(-1);
 const [selected,setSelected]=useState(''),[tool,setTool]=useState('draw'),[label,setLabel]=useState('Object');
 const [playing,setPlaying]=useState(false),[jump,setJump]=useState('0'),[notice,setNotice]=useState('');
 const [busy,setBusy]=useState(false),[draft,setDraft]=useState(null),[history,setHistory]=useState([]);
 const [marks,setMarks]=useState([]),[revision,setRevision]=useState(0);
 const drag=useRef(null), svg=useRef(null), upload=useRef(null), frameRef=useRef(frame);
 frameRef.current=frame;
 const video=videos.find(v=>v.id===vid); const ready=imageKey===vid+'-'+frame;
 const chosen=boxes.find(b=>b.id===selected);
 const tell=e=>setNotice(e.message||String(e));
 const reload=()=>setRevision(n=>n+1);
 useEffect(()=>{api('/videos').then(v=>{setVideos(v);setVid(v[0]?.id||'')}).catch(tell)},[]);
 useEffect(()=>{
   if(!vid)return;
   let live=true;
   api('/videos/'+vid+'/box-frames').then(m=>{if(live)setMarks(m)}).catch(tell);
   return()=>{live=false};
 },[vid,revision]);
 useEffect(()=>{
   setLoaded(-1);setBoxes([]);setDraft(null);drag.current=null;
   if(!vid)return;
   let live=true;
   api('/videos/'+vid+'/boxes?frame='+frame).then(b=>{if(live){setBoxes(b);setLoaded(vid+'-'+frame+'-'+revision)}}).catch(e=>{if(live)tell(e)});
   return()=>{live=false};
 },[vid,frame,revision]);
 useEffect(()=>{setJump(String(frame))},[frame]);
 useEffect(()=>{
   if(!playing||!video||!ready||loaded!==vid+'-'+frame+'-'+revision)return;
   if(frame>=video.frame_count-1){setPlaying(false);return}
   const delay=Math.max(15,(video.timestamps[frame+1]-video.timestamps[frame])*1000);
   const t=setTimeout(()=>{setImageKey("");setFrame(f=>Math.min(f+1,video.frame_count-1))},delay);
   return()=>clearTimeout(t);
 },[playing,video,frame,ready,loaded,vid,revision]);
 const go=useCallback(n=>{if(!video)return;setPlaying(false);const next=Math.max(0,Math.min(video.frame_count-1,Math.round(n)||0));if(next!==frameRef.current)setImageKey("");setFrame(next);setSelected('')},[video]);
 const mutate=async(action,record=true)=>{
   if(busy)return;
   setBusy(true);setNotice('');
   try{
     const base='/videos/'+vid+'/boxes';
     let result;
     if(action.type==='create')result=await api(base,{method:'POST',body:JSON.stringify(payload(action.after))});
     if(action.type==='update')result=await api(base+'/'+action.before.id,{method:'PATCH',body:JSON.stringify(payload({...action.after,version:action.before.version}))});
     if(action.type==='delete')result=await api(base+'/'+action.before.id+'?version='+action.before.version,{method:'DELETE'});
     if(record)setHistory(h=>[...h.slice(-49),{...action,result}]);
     setSelected(result?.id||'');reload();
     return result || true;
   }catch(e){tell(e);reload();return false}finally{setBusy(false)}
 };
 const undo=async()=>{
   if(!history.length||busy)return;
   const a=history[history.length-1];
   let inverse;
   if(a.type==='create')inverse={type:'delete',before:a.result};
   if(a.type==='delete')inverse={type:'create',after:a.before};
   if(a.type==='update')inverse={type:'update',before:a.result,after:a.before};
      const restored=await mutate(inverse,false);
   if(restored){
     setHistory(h=>h.slice(0,-1).map(entry=>{
       const oldId=(a.before||a.result)?.id;
       if(restored.id && entry.result?.id===oldId)return {...entry,result:restored};
       return entry;
     }));
     go((a.before||a.after).frame);
   }
 };
 const remove=()=>{if(chosen&&!busy)mutate({type:'delete',before:chosen})};
 useEffect(()=>{
   function key(e){
     if(['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)||e.target.isContentEditable)return;
     if(e.code==='Space'){e.preventDefault();setPlaying(p=>!p)}
     else if(e.key==='ArrowRight'){e.preventDefault();go(frameRef.current+1)}
     else if(e.key==='ArrowLeft'){e.preventDefault();go(frameRef.current-1)}
     else if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();remove()}
     else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();undo()}
     else if(e.key.toLowerCase()==='d')setTool('draw');
     else if(e.key.toLowerCase()==='v')setTool('select');
   }
   window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key);
 });
 function point(e){
   const r=svg.current.getBoundingClientRect();
   return {x:Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),y:Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))};
 }
 function down(e){
   if(!ready||loaded!==vid+'-'+frame+'-'+revision||busy||playing)return;
   const p=point(e), hit=e.target.closest('[data-box]'), id=hit?.getAttribute('data-box');
   if(hit && (tool==='select'||e.target.getAttribute('data-handle')==='resize')){
     const b=boxes.find(x=>x.id===id);if(!b)return;
     setSelected(id);setLabel(b.label);drag.current={kind:e.target.getAttribute('data-handle')==='resize'?'resize':'move',p,box:b};
   }else if(tool==='draw'){setSelected('');drag.current={kind:'draw',p};}
   else {setSelected('');return}
   e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);
 }
 function move(e){
   const d=drag.current;if(!d)return;
   const p=point(e),dx=p.x-d.p.x,dy=p.y-d.p.y;
   if(d.kind==='draw')setDraft({frame,label:label.trim()||'Object',...rectFromPoints(d.p,p)});
   else if(d.kind==='move'){const b=d.box;setDraft(moveRect(b,dx,dy))}
   else {const b=d.box;setDraft(resizeRect(b,dx,dy))}
 }
 function up(e){
   const d=drag.current;drag.current=null;
   if(d&&draft&&draft.w>.004&&draft.h>.004){
     if(d.kind==='draw')mutate({type:'create',after:draft});
     else mutate({type:'update',before:d.box,after:draft});
   }
   setDraft(null);
 }
 async function onUpload(e){
   const input=e.target; const file=input.files?.[0];if(!file)return;
   setBusy(true);setNotice('Processing video…');
   try{const form=new FormData();form.append('file',file);const v=await api('/videos',{method:'POST',body:form});
     setImageKey("");setVideos(a=>[...a,v]);setVid(v.id);setFrame(0);setHistory([]);setPlaying(false);setSelected('');setNotice('Video ready.');
   }catch(err){tell(err)}finally{setBusy(false);input.value=''}
 }
 function switchVideo(id){if(id===vid)return;setVid(id);setFrame(0);setPlaying(false);setSelected('');setHistory([]);setImageKey('')}
 const valid=ready&&loaded===vid+'-'+frame+'-'+revision;
 const displayBoxes=boxes.map(b=>draft?.id===b.id?draft:b);
 if(draft&&!draft.id)displayBoxes.push(draft);
 return <div className="app">
  <header><div className="brand"><span className="brandmark"><Icon name="box" size={23}/></span><strong>FrameReview</strong><span className="divider"/><span className="subbrand">Annotation studio</span></div><div className="online" role="status"><i/> {busy?'Saving / processing…':'All changes saved'}</div></header>
  <div className="layout">
   <aside className="library"><div className="eyebrow">WORKSPACE</div><div className="navactive"><Icon name="grid"/> Review desk</div>
    <div className="libraryhead"><span className="eyebrow">VIDEO LIBRARY</span><span className="count">{videos.length}</span></div>
    {videos.map((v,i)=><button key={v.id} className={'clip '+(vid===v.id?'active':'')} onClick={()=>switchVideo(v.id)}><span className="clipicon"><Icon name="film" size={19}/></span><span><b>{v.name}</b><small>{v.frame_count} frames · Clip {String(i+1).padStart(2,'0')}</small></span></button>)}
    <button className="upload" onClick={()=>upload.current.click()} disabled={busy}><Icon name="upload"/> Upload clip</button>
    <input ref={upload} type="file" accept="video/*" hidden onChange={onUpload}/>
    <div className="sidefoot"><Icon name="layers" size={17}/> Frame-indexed workspace</div>
   </aside>
   <main><div className="crumb">Workspace <Icon name="chevron" size={13}/> Review desk</div>
    <div className="heading"><div><div className="eyebrow accent">VIDEO ANNOTATION</div><h1>Review desk</h1><p>Inspect frames and refine object annotations.</p></div>
     {video&&<a className="export" href={'/api/videos/'+vid+'/export'} download="annotations.coco.json"><Icon name="download"/> Export COCO</a>}</div>
    {!video&&<div className="notice" role="status">{notice||'Loading video library…'}</div>}
    {video&&<div className="desk">
     <section className="playercard">
      <div className="cardtop"><div className="titleline"><span className="live-dot"/><b>{video.name}</b></div><span className="tag">{video.width} × {video.height}</span></div>
      <div className="stage">
       <div className="picture" style={{aspectRatio:video.width+'/'+video.height,width:'min(100%, '+(video.width/video.height*45)+'vh)'}}>
        <img key={vid+'-'+frame} src={'/api/videos/'+vid+'/frames/'+frame} alt={'Video frame '+frame} onLoad={()=>setImageKey(vid+'-'+frame)} onError={()=>{setImageKey('');setNotice('Frame could not be loaded.')}}/>
        <svg ref={svg} data-ready={valid ? "true" : "false"} className={'overlay '+tool} viewBox="0 0 1000 1000" preserveAspectRatio="none" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={()=>{drag.current=null;setDraft(null)}}>
         {valid&&displayBoxes.map((b,i)=><g key={b.id||'draft'} data-box={b.id} className={b.id===selected?'selectedbox':''}>
          <rect data-box={b.id} x={b.x*1000} y={b.y*1000} width={b.w*1000} height={b.h*1000} vectorEffect="non-scaling-stroke"/>
          {b.id===selected&&<rect data-box={b.id} data-handle="resize" className="handle" x={(b.x+b.w)*1000-7} y={(b.y+b.h)*1000-10} width="14" height="20" vectorEffect="non-scaling-stroke"/>}
         </g>)}
        </svg>
        {valid&&displayBoxes.map((b,i)=><span key={b.id||'draft'} className={'boxtag'+(b.y<.05?' inside':'')} style={{left:b.x*100+'%',top:b.y*100+'%'}}>{b.label}</span>)}
       </div>
      </div>
      <div className="transport">
       <div className="transportrow"><div className="controls">
        <button title="Previous frame (Left)" onClick={()=>go(frame-1)} disabled={frame===0}><Icon name="prev"/></button>
        <button className="play" title="Play / pause (Space)" onClick={()=>setPlaying(p=>!p)}><Icon name={playing?'pause':'play'}/></button>
        <button title="Next frame (Right)" onClick={()=>go(frame+1)} disabled={frame===video.frame_count-1}><Icon name="next"/></button>
       </div><div className="framecounter"><span>FRAME</span> <b>{fmt(frame)}</b> / {fmt(video.frame_count-1)}</div></div>
       <div className="timeline"><div className="ticks">{marks.map(m=><i key={m} style={{left:(m/Math.max(1,video.frame_count-1)*100)+'%'}}/>)}</div>
        <input aria-label="Frame timeline" type="range" min="0" max={video.frame_count-1} value={frame} onChange={e=>go(+e.target.value)} style={{'--progress':frame/Math.max(1,video.frame_count-1)*100+'%'}}/>
       </div>
       <div className="timelabels"><span>0:00</span><span>{(video.timestamps[frame]||0).toFixed(3)} s</span><span>{video.timestamps.at(-1).toFixed(1)} s</span></div>
      </div>
     </section>
     <section className="inspector"><div className="inspecthead"><div><div className="eyebrow">INSPECTOR</div><h2>Annotations</h2></div><span className="count">{boxes.length}</span></div>
      <div className="insbody"><label className="fieldlabel">Tool</label><div className="toolgroup">
       <button className={tool==='draw'?'chosen':''} onClick={()=>setTool('draw')}><Icon name="box"/> Draw <kbd>D</kbd></button>
       <button className={tool==='select'?'chosen':''} onClick={()=>setTool('select')}><Icon name="cursor"/> Select <kbd>V</kbd></button></div>
       <label className="fieldlabel" htmlFor="label">Object label</label><input id="label" value={label} maxLength={80} onChange={e=>setLabel(e.target.value)} placeholder="Object"/>
       <div className="sectionline"><b>Current frame</b><span>#{fmt(frame)}</span></div>
       <div className="boxlist">{boxes.length?boxes.map((b,i)=><button key={b.id} className={'boxitem '+(selected===b.id?'picked':'')} onClick={()=>{setSelected(b.id);setLabel(b.label);setTool('select')}}><span className="swatch"/><span><b>{b.label}</b><small>Box {i+1} · {Math.round(b.w*video.width)} × {Math.round(b.h*video.height)} px</small></span></button>):<div className="empty">No boxes on this frame. Drag on the image to draw one.</div>}</div>
       {chosen&&<button className="apply" disabled={busy||!label.trim()} onClick={()=>mutate({type:'update',before:chosen,after:{...chosen,label:label.trim()}})}>Apply label to selected box</button>}
       <div className="actions"><button disabled={!chosen||busy} onClick={remove}><Icon name="trash"/> Delete</button><button disabled={!history.length||busy} onClick={undo}><Icon name="undo"/> Undo</button></div>
       <div className="sectionline"><b>Jump to frame</b></div>
       <form className="jump" onSubmit={e=>{e.preventDefault();go(+jump)}}><input aria-label="Frame number" type="number" min="0" max={video.frame_count-1} value={jump} onChange={e=>setJump(e.target.value)}/><button>Go <Icon name="chevron" size={15}/></button></form>
      </div>
     </section>
    </div>}
    {notice&&<div role="status" className="notice">{notice}<button onClick={()=>setNotice('')}>Dismiss</button></div>}
    <div className="shortcuts"><span><Icon name="clock" size={16}/> Keyboard shortcuts</span><span><kbd>←</kbd><kbd>→</kbd> Step</span><span><kbd>Space</kbd> Play</span><span><kbd>D</kbd> Draw</span><span><kbd>V</kbd> Select</span><span><kbd>Del</kbd> Delete</span><span><kbd>Ctrl Z</kbd> Undo</span></div>
   </main>
  </div>
 </div>
}
createRoot(document.getElementById('root')).render(<App/>);





