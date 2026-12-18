from pathlib import Path
s=Path('levels-writer.mjs').read_text()
s=s.replace('var levels =','var buildings = new Map();\nvar levels =')
s=s.replace('if (info) {','''if (info) {
    if (!buildings.has(layer)) {
      const bid = buildings.size===0 ? state.buildingId : emit("IFCBUILDING", "'"+state.newGlobalId()+"',"+state.ownerRef+",'"+esc(info.building)+"',$,$,#"+state.worldPlacementId+",$,$,.ELEMENT.,$,$,$");
      buildings.set(layer,{bid,ids:[]});
    }
    info.label=layer+" / "+info.label;''').replace('    sid = levels.get(info.label);','''    sid = levels.get(info.label);
    const storeys=buildings.get(layer).ids;
    if (!storeys.includes(sid)) storeys.push(sid);''')
s=s.replace("'Building',$,$,#${buildingPlacementId}","'${esc(process.env.PRIMARY||'City context')}',$,$,#${buildingPlacementId}")
s=s.replace('emitRelAggregates(structure.siteId, [structure.buildingId], structure);','emitRelAggregates(structure.siteId, buildings.size ? Array.from(buildings.values(), b=>b.bid) : [structure.buildingId], structure);').replace('emitRelAggregates(structure.buildingId, structure.storeyIds, structure);','for(const b of buildings.values()) emitRelAggregates(b.bid,b.ids,structure);')
Path('fusion/city.mjs').write_text(s)
