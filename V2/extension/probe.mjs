import fs from 'node:fs'
const base=process.env.IFC_WASM_DIR ? process.env.IFC_WASM_DIR+'/' : process.cwd()+'/node_modules/@ifc-lite/wasm/pkg/'
const {default:init,IfcAPI}=await import(base+'ifc-lite.js')
await init({module_or_path: fs.readFileSync(base+'ifc-lite_bg.wasm')})
const api=new IfcAPI()
try{
for (const file of process.argv.slice(2)){
 const content=fs.readFileSync(file,'utf8')
 const m=api.parseMeshes(content)
 try{
  const colors=new Set(),ids=new Set()
  for(let i=0;i<m.length;i++){
   const e=m.get(i)
   try{if(!i)console.log(e.origin,e.positions.slice(0,6),e.localToWorld);colors.add([...e.color].map(x=>Math.round(x*255)).join(','));ids.add(e.expressId)}finally{e.free()}
  }
  const expected=content.split('=IFCTRIANGULATEDFACESET(').length-1
  console.log(JSON.stringify({file,expected,products:ids.size,meshes:m.length,triangles:m.totalTriangles,colors:colors.size}))
  if(ids.size!==expected)process.exitCode=1
 }finally{m.free()}
}
}finally{api.free()}
