import {IfcParser} from './packages/parser/src/ifc-parser'
import {readFileSync,writeFileSync} from 'node:fs'
const bytes=readFileSync('Manhattan.ifc')
const {entityIndex:idx}=await new IfcParser().parseColumnar(bytes.buffer,{disableWorkerScan:true})
const offsets=idx.byType.get('IFCCARTESIANPOINTLIST3D').map(id=>{
 let p=idx.byId.get(id),t=idx.byId.get(id+1)
 if(t.type!=='IFCTRIANGULATEDFACESET')throw Error(id)
 return [p.byteOffset,p.byteOffset+p.byteLength,t.byteOffset,t.byteOffset+t.byteLength]
})
console.log(offsets.length,offsets[0],offsets.at(-1))
for(let i=0;i<4;i++){let a=offsets[0][i];console.log(bytes.subarray(a-8,a+30).toString())}
writeFileSync('offsets.json',JSON.stringify(offsets))
