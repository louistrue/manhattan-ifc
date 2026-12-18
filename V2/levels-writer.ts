import {IfcCreatorState} from './packages/create/src/ifc-creator-state'
import {esc,num} from './packages/create/src/ifc-creator-math'
import {uuidToIfcGuid,uuidFromSeed} from '@ifc-lite/encoding'
import {createInterface} from 'node:readline'
import {writeFileSync,renameSync,openSync,closeSync,writeSync,readSync,unlinkSync} from 'node:fs'
const path=process.argv[2],title=path.split('/').pop().replace(/\.ifc$/,'')
const state=new IfcCreatorState({Schema:'IFC4X3',Name:title,Author:'Manhattan | IFC-Lite',Description:'NYC Open Data + OpenStreetMap contributors (ODbL) https://www.openstreetmap.org/copyright | City model, ' + (process.argv[3]==='flat'?'level grade':'estimated terrain from municipal elevations')})
state.terrainWriter().setGeoreferencing({Name:'EPSG:32618',Eastings:585000,Northings:4515000,OrthogonalHeight:0,XAxisAbscissa:1,XAxisOrdinate:0,Scale:1})
// Spool complete IFC-Lite STEP lines between products so a single model can exceed V8's string limit.
const part=path+'.data'
const fd=openSync(part,'w+')
const lines=Reflect.get(state,'lines') as string[]
if(!Array.isArray(lines))throw Error('IFC-Lite state changed')
const offsets:number[][]=[]
let bytes=0,total=0
function flush(){
 const batch=lines.splice(0)
 const buf=Buffer.from(batch.join('\n')+'\n')
 let cursor=bytes
 for(const line of batch){
   const end=cursor+Buffer.byteLength(line)
   if(line.includes('=IFCCARTESIANPOINTLIST3D('))offsets.push([cursor,end])
   if(line.includes('=IFCTRIANGULATEDFACESET('))offsets.at(-1).push(cursor,end)
   cursor=end+1
 }
 if(cursor!==bytes+buf.length)throw Error('index')
 for(let i=0;i<buf.length;)i+=writeSync(fd,buf,i,buf.length-i)
 bytes=cursor;total+=batch.length
}
const levels=new Map()
const emit=state.emitEntity,stats={},guids=new Set()
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
 const [layer,key,name,color,v,t,info]=JSON.parse(line)
 let sid
 if(info){
   if(!levels.has(info.label)){
     levels.set(info.label,state.addStorey({Name:info.label,Elevation:info.z,Description:info.description},(id,loc)=>{
       const pt=emit('IFCCARTESIANPOINT','('+loc.map(num).join(',')+')')
       const ax=emit('IFCAXIS2PLACEMENT3D','#'+pt+',$,$')
       return emit('IFCLOCALPLACEMENT','#'+id+',#'+ax)
     }))
   }
   sid=levels.get(info.label)
 }
 const placement=state.worldPlacementId
 const guid=uuidToIfcGuid(uuidFromSeed('Manhattan-2026/'+key))
 if(guids.has(guid))throw Error(key)
 guids.add(guid)
 const point=emit('IFCCARTESIANPOINTLIST3D','('+v.map(p=>'('+p.map(num).join(',')+')').join(',')+'),$')
 const mesh=emit('IFCTRIANGULATEDFACESET','#'+point+',$,$,('+t.map(([a,b,c])=>'('+(a+1)+','+(b+1)+','+(c+1)+')').join(',')+'),$')
 const body=emit('IFCSHAPEREPRESENTATION',`#${state.subContextBody},'Body','Tessellation',(#${mesh})`)
 const shape=emit('IFCPRODUCTDEFINITIONSHAPE',`$,$,(#${body})`)
 const id=emit('IFCBUILDINGELEMENTPROXY',`'${guid}',${state.ownerRef},'${esc(name.slice(0,250))}',$,'${layer}',#${placement},#${shape},'${key}',.USERDEFINED.`)
 if(sid) state.storeyElements.get(sid).push(id); else state.siteElements.push(id)
 state.elementSolids.set(id,[mesh])
 state.elementColors.set(id,{name:color,rgb:color.slice(1).match(/../g).map(h=>parseInt(h,16)/255)})
 const s=stats[layer]??={products:0,triangles:0}
 s.products++;s.triangles+=t.length
 if(lines.length>=1000)flush()
}
if(!guids.size)throw Error('Empty selection')
if(lines.length)flush()
const result=state.finalizeToIfc()
const split=result.content.indexOf('DATA;\n')+6
const header=result.content.slice(0,split),tail=result.content.slice(split)
const dest=openSync(path+'.tmp','w')
writeFileSync(dest,header)
const buf=Buffer.alloc(8*1024*1024)
for(let p=0;p<bytes;){
 const n=readSync(fd,buf,0,buf.length,p);if(!n)throw Error('premature EOF')
 writeFileSync(dest,buf.subarray(0,n));p+=n
}
writeFileSync(dest,tail)
closeSync(dest);closeSync(fd);unlinkSync(part)
if(offsets.length!==guids.size||offsets.some(row=>row.length!==4))throw Error('offsets')
if(process.env.INDEX)writeFileSync(path+'.index',JSON.stringify(offsets.map(row=>row.map(b=>b+Buffer.byteLength(header)))))
renameSync(path+'.tmp',path)
console.log(JSON.stringify({path,entityCount:total+result.stats.entityCount,fileSize:bytes+result.stats.fileSize,products:guids.size,stats}))
