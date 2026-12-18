s=open('../writer.ts').read().replace("import {writeFileSync,renameSync}", "import {writeFileSync,renameSync,openSync,closeSync,writeSync,readSync,unlinkSync}")
s=s.replace("const emit=state.emitEntity", """// Spool complete IFC-Lite STEP lines between products so a single model can exceed V8's string limit.
const part=path+'.data'
const fd=openSync(part,'w+')
const lines=Reflect.get(state,'lines') as string[]
if(!Array.isArray(lines))throw Error('IFC-Lite state changed')
const offsets:number[][]=[]
let bytes=0,total=0
function flush(){
 const batch=lines.splice(0)
 const buf=Buffer.from(batch.join('\\n')+'\\n')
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
const emit=state.emitEntity""").replace(" s.products++;s.triangles+=t.length"," s.products++;s.triangles+=t.length\n if(lines.length>=1000)flush()")
s=s[:s.index('const result=')]+"""if(lines.length)flush()
const result=state.finalizeToIfc()
const split=result.content.indexOf('DATA;\\n')+6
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
"""
open('writer.ts','w').write(s)
