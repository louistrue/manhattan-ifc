# Manhattan landmark tower references

The tower meshes use municipal plan geometry at grade and architectural references for the exterior above it. Published heights describe the modeled architectural tops, including spires where applicable. The Empire State Building includes its broadcast antenna. The five historical towers listed in the CityGML notes also use survey sections to locate their main shafts and setbacks.

## Source geometry

- [NYC Open Data Building Footprints](https://data.cityofnewyork.us/City-Government/Building-Footprints/5zhs-2jue) and its [NYC OTI BUILDING ArcGIS layer](https://services6.arcgis.com/yG5s3afENB5iO9fj/arcgis/rest/services/BUILDING_view/FeatureServer/0). The selected source polygons, building identification numbers (BINs), and DOITT IDs are preserved in `towers-footprints.json`. Ground plans and mask polygons come from these municipal records.
- [NYC 3-D Building Model](https://data.cityofnewyork.us/d/tnru-abg2). Horizontal sections through the project’s CityGML-derived base meshes informed the shaft offsets and setback dimensions for the Empire State Building, Chrysler Building, 30 Rockefeller Plaza, Woolworth Building, and One57. Published heights take precedence over CityGML top elevations.

## Tower references

| Landmark | Modeled height | Exterior details and sources |
|---|---:|---|
| One World Trade Center | 541.32 m | Square podium with a ribbed skin, eight tapered facets, a rotated square parapet, and broadcast mast with rings. [SOM](https://www.som.com/projects/one-world-trade-center/), [WSP](https://www.wsp.com/en-us/projects/one-world-trade-center/), [Architectural Record](https://www.architecturalrecord.com/articles/7991-one-world-trade-center) |
| Empire State Building | 443.18 m | Stepped limestone office massing, regular window bays, observation terraces, octagonal mooring mast, and antenna. [Empire State Building facts](https://www.esbnyc.com/about/facts-figures) |
| Chrysler Building | 318.82 m | Masonry setbacks, stylized corner ornaments, and seven stainless-steel crown tiers with triangular glazing and radial seams. [Smarthistory](https://smarthistory.org/van-alen-the-chrysler-building/) |
| One Vanderbilt | 427.02 m | Tapered podium and four offset upper volumes, cool glazing, pale terracotta spandrels, and a thin spire. [KPF](https://www.kpf.com/project/one-vanderbilt), [Boston Valley Terra Cotta](https://bostonvalley.com/one-vanderbilt-production/) |
| 30 Rockefeller Plaza | 259.08 m | Long, stepped limestone slab and narrower observation terraces at the plaza end. [Skyscraper Museum](https://old.skyscraper.org/EXHIBITIONS/FAVORITES/fav_rca.htm), [Rockefeller Center](https://www.rockefellercenter.com/leasing/30-rockefeller-plaza/) |
| Central Park Tower | 472.44 m | Glazed Nordstrom podium, cantilevered shaft, changes in section, and mechanical bands. [Adrian Smith + Gordon Gill Architecture](https://www.smithgill.com/work/central_park_tower/) |
| 111 West 57th Street | 435.25 m | Steinway Hall street base, narrow north-facing glazing, colored terracotta side fins, and feathered south setbacks. [SHoP](https://www.shoparc.com/projects/111-west-57th-street-2/), [JDS Development](https://jdsdevelopment.com/portfolio/111-west-57th-street) |
| 432 Park Avenue | 425.50 m | Square concrete shaft, six wide window bays per face, and five paired windbreak levels recessed around the core. [Rafael Viñoly Architects](https://www.vinoly.com/works/432-park-avenue/), [Enclos](https://enclos.com/project/432-park-avenue/), [SLCE](https://www.slcearch.com/project/432-park-avenue/) |
| One57 | 306.15 m | Staggered glass tones and a series of rounded transitions toward Central Park. [2Portzamparc](https://www.2portzamparc.com/en/projects/one57-new-york/), [Permasteelisa](https://www.permasteelisagroup.com/historic-project/one57/) |
| 220 Central Park South | 290.17 m | Separate stepped Villa and main tower above their shared base, with a pale limestone palette. [PICCO Engineering](https://www.piccoengineering.com/stone/220-cps), [Swenson Stone](https://swensonstone.com/projects/220-central-park-south) |
| 53 West 53rd Street | 320.04 m | Angled silhouette and exposed irregular steel-colored diagrid. [Ateliers Jean Nouvel](https://www.jeannouvel.com/en/projects/53w53/), [53W53 dimensions](https://en.wikipedia.org/wiki/53W53) |
| 30 Hudson Yards | 395.02 m | KPF’s sloped glazed massing and projecting Edge deck. The footprint includes the shared development base. [KPF tower](https://www.kpf.com/project/10-30-hudson-yards), [KPF Edge](https://www.kpf.com/story/edge-30-hudson-yards), [Hudson Yards](https://www.hudsonyardsnewyork.com/live-work/work/30-hudson-yards/) |
| 3 World Trade Center | 328.88 m | Glazed podium and expressed steel corner K-bracing. [RSHP](https://rshp.com/projects/office/3-world-trade-center/), [Silverstein Properties](https://www.silversteinproperties.com/portfolio-properties/3-world-trade-center) |
| 4 World Trade Center | 297.79 m | Reflective glazing with thin mullions and the transition between two office floor plates. [Maki and Associates](https://www.maki-and-associates.co.jp/projects/WTC?lang=en) |
| Woolworth Building | 241.40 m | Broadway-side Gothic shaft, pinnacles, and tapering green crown. [NYC LPC designation](https://s-media.nyc.gov/agencies/lpc/lp/1273.pdf), [New York Landmarks Conservancy](https://nylandmarks.org/explore-ny/the-woolworth-building/) |

## Rebuild and integration

```bash
~/Manhattan/.venv/bin/python ~/Manhattan/towers.py
```

The rebuild uses NumPy, pyproj, Shapely 2.1 or later, and the adjacent footprint file. It runs offline and writes `towers.jsonl` and `towers-mask.geojson` beside the script. `--output-dir` supports an alternate destination.

Each JSONL row contains `[landmarkName, hexColor, vertices, triangles]`. Group rows by landmark name and preserve each row’s color. For a unique part key use the name and color together. Triangle indices are zero-based and local to the row. Vertex XY is EPSG:32618 in meters minus `[585000, 4515000]`. Vertex Z is in meters above each building’s modeled ground at zero. The geometry contains surface meshes for glazing and metalwork alongside massing solids. Upper-level dimensions, individual bays, ornaments, materials, and terrain relationships are exterior modeling approximations.

The mask is a WGS84 GeoJSON FeatureCollection in longitude, latitude order. Transform each base building’s representative point into WGS84 before testing whether the mask covers it, or project the mask into the base layer’s working CRS. Apply the same decision to any detail rows keyed to the base building. Against `blocks.jsonl`, the 15 masks match all 16 intended base-building records and zero collateral records. 432 Park Avenue accounts for the additional record.
