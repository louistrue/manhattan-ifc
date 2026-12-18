import fs from 'node:fs'
const base=process.env.IFC_WASM_DIR ? process.env.IFC_WASM_DIR+'/' : process.cwd()+'/node_modules/@ifc-lite/wasm/pkg/'
const {default:init,IfcAPI}=await import(base+'ifc-lite.js')
await init({module_or_path: fs.readFileSync(base+'ifc-lite_bg.wasm')})
const api=new IfcAPI()
try{
for(const file of process.argv.slice(2)){
 const content=fs.readFileSync(file,'utf8')
 const dest=fs.openSync('audit/'+file.split('/').pop()+'.bin','w')
 const m=api.parseMeshes(content)
 const ids=new Map([...content.matchAll(/^#(\d+)=IFCBUILDINGELEMENTPROXY\(.*,'([^']+)',\.USERDEFINED\.\);$/gm)].map(r=>[Number(r[1]),r[2]]))
 try{
  if(ids.size!==m.length)throw Error('product mapping '+ids.size+' / '+m.length)
  for(let i=0;i<m.length;i++){
   const e=m.get(i)
   try{
    const v=e.positions,t=e.indices
    if(!ids.has(e.expressId))throw Error('unknown id')
    fs.writeSync(dest,JSON.stringify([ids.get(e.expressId),v.length,t.length,Array.from(e.color)])+'\n')
    fs.writeSync(dest,v);fs.writeSync(dest,t)
    ids.delete(e.expressId)
   }finally{e.free()}
  }
  if(ids.size)throw Error('missing products')
 }finally{m.free();fs.closeSync(dest)}
}
}finally{api.free()}
