s=open('../browser.ts').read().replace('1000+(.475*x+.88*y-400)*.074,315+(.88*x-.475*y-15)*.074','1000+(.475*x+.88*y+200)*.072,315+(.88*x-.475*y-15)*.074')
s=s.replace("const emit=state.emitEntity","""const emit=state.emitEntity
 const chunks:Blob[]=[]
 const lines=Reflect.get(state,'lines')
 function drain(){if(lines.length)chunks.push(new Blob([lines.splice(0).join('\\n')+'\\n']))}""").replace('let base=-1,buf=',"const decoder=new TextDecoder('latin1');let base=-1,buf=").replace("buf=await source.slice(a,Math.max(d,a+4194304)).text()","buf=decoder.decode(await source.slice(a,Math.max(d,a+4194304)).arrayBuffer())")
s=s.replace(" const url=URL.createObjectURL(new Blob([state.finalizeToIfc().content]", """ drain()
 const data=state.finalizeToIfc().content,cut=data.indexOf('DATA;\\n')+6
 const url=URL.createObjectURL(new Blob([data.slice(0,cut),...chunks,data.slice(cut)]""").replace('  const [layer,key,name,x,y,color,a,b,c,d]',"  if(lines.length>=1200)drain()\n  const [layer,key,name,x,y,color,a,b,c,d]")
s=s.replace(" for(const [l,label] of Object.entries(names)){",""" Object.assign(names,{craft:'Detailed façades',haughwout:'Haughwout arcades',upper:'Upper windows',frontage:'Street façades',metro:'Track sections',portals:'Subway entrances',stations:'Station platforms',waterworks:'Hydrants',sewer:'CSO outfalls',drainage:'Drainage',life:'Traffic & people',flight:'Flight 1549 · 2009',ships:'Ships',liberty:'Liberty Island',signs:'Shop lettering','sewer-cutaway':'Sewer · schematic','water-cutaway':'Mains · schematic'})
 for(const l of [...new Set(records.map(r=>r[0]))].sort()){
  const label=names[l]||l.charAt(0).toUpperCase()+l.slice(1)""")
s=s.replace("if(!enabled.has", "if(!enabled.has").replace('Manhattan.ifc','Manhattan-V2.ifc')
open('browser.ts','w').write(s)
s=open('../split.html').read().replace('Manhattan.ifc','Manhattan-V2.ifc').replace('Manhattan</h1>','Manhattan / 02</h1>').replace("Choose the combined IFC to enable export.","Use None to pick a few layers. Flight 1549 is a historical overlay.")
open('split.html','w').write(s)
s=open('../assemble.py').read().replace('Manhattan.ifc','Manhattan-V2.ifc').replace('offsets.json','Manhattan-V2.ifc.index')
s=s.replace("header=src.read(1536).decode()","header=src.read(1536).decode(errors='replace')")
open('assemble.py','w').write(s)
s=open('../smoke.cjs').read().replace('Manhattan.ifc','Manhattan-V2.ifc').replace('Highlights/Chrysler.ifc','Scenes/Haughwout.ifc').replace('Chrysler Building','Haughwout').replace('7000','25000')
open('smoke.cjs','w').write(s)
