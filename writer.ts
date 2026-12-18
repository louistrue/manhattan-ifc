import {IfcCreatorState} from './packages/create/src/ifc-creator-state'
import {esc,num} from './packages/create/src/ifc-creator-math'
import {uuidToIfcGuid,uuidFromSeed} from '@ifc-lite/encoding'
import {createInterface} from 'node:readline'
import {writeFileSync,renameSync} from 'node:fs'
const path=process.argv[2],title=path.split('/').pop().replace(/\.ifc$/,'')
const state=new IfcCreatorState({Schema:'IFC4X3',Name:title,Author:'Manhattan | IFC-Lite',Description:'NYC Open Data + OpenStreetMap contributors (ODbL) https://www.openstreetmap.org/copyright | City model, ' + (process.argv[3]==='flat'?'level grade':'estimated terrain from municipal elevations')})
state.terrainWriter().setGeoreferencing({Name:'EPSG:32618',Eastings:585000,Northings:4515000,OrthogonalHeight:0,XAxisAbscissa:1,XAxisOrdinate:0,Scale:1})
const emit=state.emitEntity,stats={},guids=new Set()
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
 const [layer,key,name,color,v,t]=JSON.parse(line)
 const guid=uuidToIfcGuid(uuidFromSeed('Manhattan-2026/'+key))
 if(guids.has(guid))throw Error(key)
 guids.add(guid)
 const point=emit('IFCCARTESIANPOINTLIST3D','('+v.map(p=>'('+p.map(num).join(',')+')').join(',')+'),$')
 const mesh=emit('IFCTRIANGULATEDFACESET','#'+point+',$,$,('+t.map(([a,b,c])=>'('+(a+1)+','+(b+1)+','+(c+1)+')').join(',')+'),$')
 const body=emit('IFCSHAPEREPRESENTATION',`#${state.subContextBody},'Body','Tessellation',(#${mesh})`)
 const shape=emit('IFCPRODUCTDEFINITIONSHAPE',`$,$,(#${body})`)
 const id=emit('IFCBUILDINGELEMENTPROXY',`'${guid}',${state.ownerRef},'${esc(name.slice(0,250))}',$,'${layer}',#${state.worldPlacementId},#${shape},'${key}',.USERDEFINED.`)
 state.siteElements.push(id)
 state.elementSolids.set(id,[mesh])
 state.elementColors.set(id,{name:color,rgb:color.slice(1).match(/../g).map(h=>parseInt(h,16)/255)})
 const s=stats[layer]??={products:0,triangles:0}
 s.products++;s.triangles+=t.length
}
if(!guids.size)throw Error('Empty selection')
const result=state.finalizeToIfc()
writeFileSync(path+'.tmp',result.content);renameSync(path+'.tmp',path)
console.log(JSON.stringify({path,...result.stats,products:guids.size,stats}))
