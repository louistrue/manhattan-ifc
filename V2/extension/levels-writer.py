from pathlib import Path
base=Path('writer.ts').read_text()
base=base.replace('const emit=state.emitEntity',"""const levels=new Map()
const emit=state.emitEntity""").replace('const [layer,key,name,color,v,t]=JSON.parse(line)',"""const [layer,key,name,color,v,t,info]=JSON.parse(line)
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
 const placement=state.worldPlacementId""").replace('#${state.worldPlacementId}', '#${placement}').replace('state.siteElements.push(id)','if(sid) state.storeyElements.get(sid).push(id); else state.siteElements.push(id)')
Path('levels-writer.ts').write_text(base)
