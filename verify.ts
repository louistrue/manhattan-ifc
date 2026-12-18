import {IfcParser} from './packages/parser/src/ifc-parser'
import {readFileSync} from 'node:fs'
for(const path of process.argv.slice(2)){
 const buf=readFileSync(path)
 const s=await new IfcParser().parseColumnar(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length),{disableWorkerScan:true})
 const idx=s.entityIndex, counts=['IFCBUILDINGELEMENTPROXY','IFCTRIANGULATEDFACESET','IFCCARTESIANPOINTLIST3D','IFCSTYLEDITEM','IFCMAPCONVERSION'].map(k=>idx.byType.get(k)?.length)
 console.log(JSON.stringify({path,entities:idx.byId.size,counts}))
 if(!counts[0]||counts.slice(0,4).some(x=>x!==counts[0])||counts[4]!==1)throw Error('invalid counts')
}
