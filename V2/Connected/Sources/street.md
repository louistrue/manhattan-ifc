# Manhattan V2 street audit

| Deliverable | Integration | Products | Triangles | Largest product |
|---|---|---:|---:|---:|
| `haughwout.jsonl` | Append to the 70 existing `haughwout` packets | 9 | 276 | 22 vertices |
| `times-replace.jsonl` | Replace the 102 existing `times` packets | 130 | 4,420 | 272 vertices |
| `memorial.jsonl` | Load as a standalone Memorial layer | 12 | 1,560 | 1,280 vertices |

Both building deliverables include their host shells. When composing a scene that already includes `blocks`, filter the corresponding source shell from `blocks` to avoid drawing it twice. All records are `[name,color,vertices,faces]` with zero-based triangle indices and absolute V2 world XYZ in metres. The inherited XY frame is EPSG:32618 minus (585000, 4515000), with Z up.

## Haughwout

- Copied `blocks-4746`, BIN 1007227, from the V2 `blocks` layer. Added five schematic floor slabs at Z 7.652, 13.522, 17.913, 22.303 and 26.693 m using the survey wall ring and the floor rhythm encoded in `facade.py`. The 0.14 m slab inset keeps floor edges behind the shell. These are modeled section levels.
- Added three concealed belt-trim backing strips across the long arcade runs. Each crosses the survey wall and reaches behind the existing trim at Z 13.032–13.152 m. Existing arcade packets retain their source geometry.
- Survey provenance is described in `References/base.md`. The façade source and five-story description are in `References/street-detail.md`. [NYC Landmarks Preservation Commission designation](https://s-media.nyc.gov/agencies/lpc/lp/0017.pdf)

## One Times Square and TKTS

- Used `blocks-12730`, BIN 1022581. The shell had six unmatched indexed edges at two vertical T-junctions. Split two wall triangles on the existing junction vertices. The repaired closed shell retains the survey coordinates and both roof elevations, 84.477 and 118.398 m.
- Added 26 schematic slab levels in the surveyed envelope, with reduced footprints above the setback. Slab spacing is illustrative. The owner gives the story count. [One Times Square](https://onetimessquare.com/press-release/one-times-square-launches-times-travel)
- Refit all 34 display assemblies to survey walls, preserving their color sequence. Their surrounds now enter the host skin and overlap the colored display backing. The nine-panel stack was compressed vertically to fit the surveyed 84.477 m wall, where the source stack had reached 112.256 m. Added a roof collar around the mast and welded coincident ball pole vertices.
- Replaced the two low, grade-level TKTS balustrades with 28 tread-mounted glass panels on each side. Retained the source treads, Duffy plaza and Duffy sign from `times`. Source treads embed into the modeled plaza by 24–62 mm at their corners. The original small seams between some individual treads remain. The Duffy sign attachment was outside the host and stair contact checks. The legacy placement and colors come from `../times.py`, OSM-derived features, and V2 terrain adjustment. [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

## Memorial

- Used the ten North and South Pool packets in `places` as the source, retaining both bronze parapets and the mapped pool and central opening outlines. The standalone layer contains pool geometry only.
- Cut each opening through the basin mesh, added dark lining and a recessed bottom, and offset each waterfall strip 12 mm inward from its cascade wall to remove coplanar rendering. Strips face inward and reach the water surface. The modeled drops are 9.144 m to the basin and 6.096 m farther into the void, from the Memorial's published 30 and 20 ft dimensions. Local mapping and placement are recorded in `../plaza.py`, `../drape.py`, and `References/base.md`. [9/11 Memorial design](https://www.911memorial.org/visit/memorial/about-memorial)

## Checks

From V2, these bounded single-CPU commands generated the packets from SQLite opened with `mode=ro` and checked the files on readback.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:..:extension timeout 25s taskset -c 0 ../.venv/bin/python audit/street/build.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:..:extension timeout 25s taskset -c 0 ../.venv/bin/python audit/street/check.py
```

Passed four-field JSONL, finite coordinates, valid indices, nondegenerate triangles, vertex limit, positive signed volume and oppositely paired edges on closed products. Waterfall strips were checked as inward-facing sheets. Contact checks covered Haughwout slab containment and belt backing, One Times Square slab containment and display/frame/host contact, mast and collar, TKTS guards and plaza support, and both Memorial basin openings and vertical drops. IFC conversion, render inspection and fleet validation remain pending.
