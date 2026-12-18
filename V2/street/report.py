from pathlib import Path
import orjson as j
root=Path(__file__).parent
v=j.loads((root/'validation.json').read_bytes())
cp=root/'counts.json'
counts=j.loads(cp.read_bytes())
layers=['markings','furniture','sidewalks']
for layer in layers:
    counts[layer]=v[layer]['triangles']
cp.write_bytes(j.dumps(counts,option=j.OPT_INDENT_2))
props=sum(v[k]['products'] for k in layers)
report=['## Delivery checks','',
        '| Layer | Products | Triangles | Largest product, vertices |',
        '| --- | ---: | ---: | ---: |']
for layer in layers:
    row=v[layer]
    report.append(f"| {layer} | {row['products']:,} | {row['triangles']:,} | {row['max_vertices_per_product']:,} |")
report += ['',f"Total **{v['total_triangles']:,} triangles** across {props:,} products. "
           f"The minimum sampled paint clearance over the nominal terrain-following road top was "
           f"{1000*v['markings']['minimum_paint_clearance_m']:.1f} mm, checked at every vertex and triangle centroid. "
           "The validator checked finite coordinates, nondegenerate triangles, index bounds, and the vertex cap.",
           '',f"Source layouts include {sum(counts[k] for k in counts if k.startswith(('ArcGIS mapped crossing','OSM mapped crossing','OSM crossing points','NYC DOT enhanced'))):,} crossings, "
           f"{counts['Traffic signal assemblies']:,} signals, {counts['Streetlamp assemblies']:,} lamps, "
           f"{counts['Stop signs']+counts['Yield signs']:,} signs, {counts['Benches']:,} benches, "
           f"{counts['Bus shelters']:,} shelters, {counts['Waste baskets']:,} baskets, and "
           f"{counts['Citi Bike stations']:,} Citi Bike stations with {counts['Citi Bike dock positions']:,} dock positions.",
           '', '| Focus area | Crossing layouts | Marking triangles | Furniture triangles | Sidewalk triangles |',
           '| --- | ---: | ---: | ---: | ---: |']
for area in ('Times Square','SoHo','World Trade Center','Grand Central'):
    figures=' | '.join(f"{v[layer]['triangles_by_area'].get(area,0):,}" for layer in layers)
    report.append(f"| {area} | {counts[area+' crossing layouts']:,} | {figures} |")
p=root/'street.md'
p.write_text(p.read_text().split('## Delivery checks')[0].rstrip()+'\n\n'+'\n'.join(report)+'\n')
