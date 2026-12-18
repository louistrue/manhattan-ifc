from pathlib import Path
exec(Path('assemble.py').read_text().replace('Manhattan.sqlite','fusion/city.sqlite').replace('Manhattan-V2.ifc','Connected/Manhattan-Connected.ifc').replace('Split-Manhattan.html','Connected/Split.html').replace('where layer!="flight"',''))
p=Path('Connected/Split.html')
p.write_text(p.read_text().replace('Manhattan-V2.ifc','Manhattan-Connected.ifc').replace('Manhattan / 02','Manhattan / Connected').replace('Flight 1549 is supplied as a separate IFC.','Deselect flight for a present-day scene. Selections use site grouping.'))
Path('fusion/smoke.cjs').write_text(Path('smoke.cjs').read_text().replace('Split-Manhattan.html','Connected/Split.html').replace('Manhattan-V2.ifc','Connected/Manhattan-Connected.ifc').replace('Scenes/Haughwout.ifc','fusion/test.ifc').replace('split-check.png','fusion/split.png').replace('Haughwout','Dey Street').replace('blocks','midtown').replace('25000','90000'))
from extension.catalog import labels
import json
labels.update(gct='Grand Central Terminal',nypl='Schwarzman Building',patrick='St Patrick’s Cathedral',met='Met Fifth Avenue',thresholds='Tower approaches',midtown='Midtown transfers',downtown='Downtown transfers',access='Station connections',utility='Utility branches',concourse='Fulton and concourses',atrium='Maiden Lane atrium',penn='Penn and Moynihan',times='Times Square')
s=p.read_text()
start='for (const l of [...new Set(records.map((r) => r[0]))].sort())'
assert start in s
s=s.replace(start,'Object.assign(names,'+json.dumps(labels)+');'+start)
s=s.replace('<section><h2>Layers','''<section><h2>Quick selection</h2><div class="row"><button id="present">Present day</button><button id="below">Subway and transfers</button><button id="infra">Water and drainage</button><button id="tall">Tower interiors and shells</button></div></section><section><h2>Layers''')
s=s.replace('$("save").onclick = save;', '''for(const [id,ls] of Object.entries({present:null,below:'portals access metro stations concourse oculus visitors midtown downtown penn',infra:'waterworks sewer drainage utility water-cutaway sewer-cutaway',tall:'empire aspire centralpark chrysler cps220 edge one57 park432 rainbow steinway summit west53 woolworth wtc3 wtc4 thresholds'})){
 $(id).onclick=()=>{enabled.clear();$('filter').value='';for(const b of $('layers').querySelectorAll('input')){b.checked=ls?ls.split(' ').includes(b.value):b.value!=='flight';if(b.checked)enabled.add(b.value)}refresh()}}
 $("save").onclick = save;''')
assert 'enabled.clear()' in s
p.write_text(s)
q=Path('fusion/smoke.cjs')
q.write_text(q.read_text().replace("await p.locator('#filter').fill('Dey Street')","""await p.locator('#below').click()
if(!await p.locator('input[value="midtown"]').isChecked()||await p.locator('input[value="blocks"]').isChecked())throw Error('selection')
await p.locator('#filter').fill('Dey Street')"""))
