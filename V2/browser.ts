import {IfcCreatorState} from './packages/create/src/ifc-creator-state'
import {esc} from './packages/create/src/ifc-creator-math'
import {uuidToIfcGuid,uuidFromSeed} from '@ifc-lite/encoding'
const $=id=>document.getElementById(id)
let selected=[],region=null,start=null,file,records,layers,extent,coast,expected,header
const enabled=new Set()
const canvas=$('map'),g=canvas.getContext('2d')
function project(x,y){return [1000+(.475*x+.88*y+200)*.072,315+(.88*x-.475*y-15)*.074]}
function path(x,y){const r=canvas.getBoundingClientRect();return [(x-r.left)*canvas.width/r.width,(y-r.top)*canvas.height/r.height]}
function draw(){
 g.fillStyle='#123644';g.fillRect(0,0,2000,630)
 g.fillStyle='#45606a'
 for(const ring of coast){g.beginPath();for(const pt of ring)g.lineTo(...project(...pt));g.closePath();g.fill()}
 g.fillStyle='#d2daca'
 for(const r of records)if(r[0]=='blocks'){const [u,v]=project(r[3],r[4]);g.fillRect(u,v,1.6,1.6)}
 if(region){let [x,y,a,b]=region;g.fillStyle='#0a1d29a8';g.beginPath();g.rect(0,0,2000,630);g.rect(x,y,a-x,b-y);g.fill('evenodd');g.lineWidth=3;g.strokeStyle='#fff6de';g.strokeRect(x,y,a-x,b-y)}
 g.fillStyle='#e7ab56'
 for(const r of selected){const [x,y]=project(r[3],r[4]);g.fillRect(x-1,y-1,2,2)}
}
function refresh(){
 let query=$('filter').value.trim().toLowerCase(),size=0
 selected=records.filter(r=>{
  if(!enabled.has(r[0])||query&&!r[2].toLowerCase().includes(query))return false
  if(region){
   const [x,y,X,Y]=region,[u,v]=project(r[3],r[4])
   if(u<x||u>X||v<y||v>Y)return false
  }
  size+=r[9]-r[6]+385;return true
 })
 $('count').textContent=selected.length.toLocaleString('en-US')+' products · ≈ '+(size/1e6).toFixed(1)+' MB'
 $('save').disabled=!file||!selected.length;draw()
}
function mark(e){if(!start)return;const [x,y]=path(e.clientX,e.clientY);region=[Math.min(start[0],x),Math.min(start[1],y),Math.max(start[0],x),Math.max(start[1],y)];refresh()}
async function save(){
 const items=selected,source=file
 $('save').disabled=true
 try{
 const state=new IfcCreatorState({Schema:'IFC4X3',Name:'Manhattan selection',Author:'Manhattan | IFC-Lite',Description:'NYC Open Data + OpenStreetMap contributors (ODbL) https://www.openstreetmap.org/copyright'})
 state.terrainWriter().setGeoreferencing({Name:'EPSG:32618',Eastings:585000,Northings:4515000,OrthogonalHeight:0,XAxisAbscissa:1,XAxisOrdinate:0,Scale:1})
 const emit=state.emitEntity
 const chunks:Blob[]=[]
 const lines=Reflect.get(state,'lines')
 function drain(){if(lines.length)chunks.push(new Blob([lines.splice(0).join('\n')+'\n']))}
 const decoder=new TextDecoder('latin1');let base=-1,buf=''
 for(let i=0;i<items.length;i++){
  if(lines.length>=1200)drain()
  const [layer,key,name,x,y,color,a,b,c,d]=items[i]
  if(base<0||d>base+buf.length){
   base=a;buf=decoder.decode(await source.slice(a,Math.max(d,a+4194304)).arrayBuffer())
   $('status').textContent='Reading geometry · '+Math.round(i/items.length*100)+'%'
  }
  const coords=buf.slice(a-base,b-base),faces=buf.slice(c-base,d-base)
  if(!coords.includes('IFCCARTESIANPOINTLIST3D(')||!faces.includes('IFCTRIANGULATEDFACESET('))throw Error('Geometry index mismatch')
  const point=emit('IFCCARTESIANPOINTLIST3D',coords.slice(coords.indexOf('(')+1,coords.lastIndexOf(')')))
  const mesh=emit('IFCTRIANGULATEDFACESET','#'+point+faces.slice(faces.indexOf(','),faces.lastIndexOf(')')))
  const guid=uuidToIfcGuid(uuidFromSeed('Manhattan-2026/'+key))
  const body=emit('IFCSHAPEREPRESENTATION',`#${state.subContextBody},'Body','Tessellation',(#${mesh})`)
  const shape=emit('IFCPRODUCTDEFINITIONSHAPE',`$,$,(#${body})`)
  const id=emit('IFCBUILDINGELEMENTPROXY',`'${guid}',${state.ownerRef},'${esc(name.slice(0,250))}',$,'${layer}',#${state.worldPlacementId},#${shape},'${key}',.USERDEFINED.`)
  state.siteElements.push(id);state.elementSolids.set(id,[mesh]);state.elementColors.set(id,{name:color,rgb:color.slice(1).match(/../g).map(h=>parseInt(h,16)/255)})
 }
 drain()
 const data=state.finalizeToIfc().content,cut=data.indexOf('DATA;\n')+6
 const url=URL.createObjectURL(new Blob([data.slice(0,cut),...chunks,data.slice(cut)],{type:'application/octet-stream'}))
 const a=document.createElement('a');a.href=url;a.download=($('filename').value.trim()||'Manhattan-selection').replace(/\.ifc$/i,'')+'.ifc';a.click()
 setTimeout(()=>URL.revokeObjectURL(url),60000)
 $('status').textContent='Exported '+items.length.toLocaleString()+' products'
 }catch(e){$('status').textContent=e.message}finally{refresh()}
}
async function main(){
 const compressed=Uint8Array.from(atob($('catalog').textContent),c=>c.charCodeAt(0))
 ;[records,coast,expected,header]=await new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'))).json()
 const names={blocks:'Building shells',towers:'Landmark towers',facades:'Window bands',bridges:'Bridges',streets:'Roadbeds',shore:'Manhattan terrain',water:'Rivers & harbor',parks:'Parks & mapped trees',canopy:'Inferred canopy',trees:'Street trees',banks:'Opposite banks',neighbors:'Riverfront context',places:'Memorial & Oculus',grove:'Memorial trees',times:'Times Square'}
 Object.assign(names,{craft:'Detailed façades',haughwout:'Haughwout arcades',upper:'Upper windows',frontage:'Street façades',metro:'Track sections',portals:'Subway entrances',stations:'Station platforms',waterworks:'Hydrants',sewer:'CSO outfalls',drainage:'Drainage',life:'Motor vehicles',people:'Scanned pedestrians',atelier:'Window displays',corner:'Street signs',flight:'Flight 1549 · 2009',ships:'Ships',liberty:'Liberty Island',signs:'Shop lettering','sewer-cutaway':'Sewer · schematic','water-cutaway':'Mains · schematic'})
 for(const l of [...new Set(records.map(r=>r[0]))].sort()){
  const label=names[l]||l.charAt(0).toUpperCase()+l.slice(1)
  enabled.add(l);const el=document.createElement('label'),box=document.createElement('input')
  box.type='checkbox';box.checked=true;box.value=l;box.onchange=()=>{box.checked?enabled.add(l):enabled.delete(l);refresh()}
  el.append(box,' '+label);$('layers').append(el)
 }
 $('source').onchange=async e=>{
  const f=e.target.files[0];file=f&&f.size===expected&&await f.slice(0,1536).text()===header?f:null
  $('status').textContent=file?'Source matched · ready to export':'Choose the original Manhattan-V2.ifc supplied with this page';refresh()
 }
 canvas.onpointerdown=e=>{start=path(e.clientX,e.clientY);canvas.setPointerCapture(e.pointerId)}
 canvas.onpointermove=mark;canvas.onpointerup=e=>{mark(e);start=null};canvas.onpointercancel=()=>start=null
 $('reset').onclick=()=>{region=null;refresh()};$('filter').oninput=refresh
 for(const action of ['all','none'])$(action).onclick=()=>{for(const b of $('layers').querySelectorAll('input')){b.checked=action==='all';b.checked?enabled.add(b.value):enabled.delete(b.value)}refresh()}
 $('save').onclick=save;refresh();$('source').disabled=false
}
main().catch(e=>$('status').textContent=e.message)
