# Downtown public pedestrian links

The model follows two public routes from the Oculus. Eastbound, it rises from the Oculus main concourse to the Fulton exit, crosses the Church Street interface, follows Dey Street to Broadway, and climbs through an intermediate landing to the existing Fulton station concourse. Westbound, it follows the north side of the North Pool, changes level into the West Concourse, and runs under West Street to the Brookfield Place pavilion. The pavilion includes six schematic escalators and a separate upper landing with a short tie to the city model's West Street paving.

The geometry includes passage slabs, linings and ceilings, repeated pilasters and light strips, indicative wayfinding panels, stair treads, handrails, and contrasting landing bands. The route is a public circulation model. Fare-controlled areas, private lobbies, lift equipment, operating conditions and code or accessibility verification are outside its scope.

## Published basis and modeled dimensions

| Link | Published basis | Model interpretation |
| --- | --- | --- |
| Oculus to Fulton Center | The state-hosted MTA opening notice places the public passage under Dey Street between Church Street and Broadway and gives 350 ft by 27 ft (106.68 × 8.23 m). The WTC map distinguishes the Oculus Main Level (C2) and Fulton Center Exit (C2M). | The Dey section is 107.54 m long and 8.23 m clear, with an estimated 3.50 m ceiling. The V2 route runs from `(-1420, -7874, -4.800)` to `(-1327, -7928, -4.800)`. The approach and two Fulton stair flights reconcile the Dey floor with the existing model's indicative elevations. |
| Oculus to Brookfield Place | The Port Authority confirms the public link through the West Concourse. The opening release describes a 600 ft (182.88 m) marble-clad corridor. The WTC map distinguishes the West Concourse levels and shows where they connect to the Oculus and Brookfield Place. | The full modeled Oculus-to-pavilion lower approach is 258.66 m in plan, including the Oculus approach, level change and pavilion apron. The modeled West Concourse and apron run from `(-1612, -7679, -9.450)` to the foot of the escalators. The published 600 ft refers to the opened corridor and was used as a scale reference. Exact limits of that measurement were unavailable. The modeled main corridor has an estimated 12 m clear width and 4.5 m ceiling. |
| Brookfield pavilion | The design and construction accounts describe the West Street pavilion in front of the Winter Garden and six escalators from the concourse about 50 ft below grade. | The model uses six parallel schematic inclines over 26 m of horizontal run and 12.91 m of rise to match the available V2 base paving. The public indoor Winter Garden junction is represented by the pavilion landing. V2 supplies a nearby outdoor paving tie, with no verified pavilion interior or Winter Garden floor at that interface. |

Intermediate landings and the route bends, vertical profile, stair counts, material colors and fixture positions are estimates. The city model's station elevations are also indicative. The reported checks are geometric comparisons within V2, with survey accuracy undetermined.

## Endpoint checks

All coordinates are absolute V2 XYZ in metres. XY follows V2's WGS 84 / UTM zone 18N offsets of 585,000 m easting and 4,515,000 m northing. Z uses the existing V2 vertical datum. Both SQLite databases were opened with `mode=ro`.

Each threshold section was checked against the union of the existing packet's top triangles at the listed Z, using a 2 mm XY tolerance for coordinate rounding. Every checked width had 0 m uncovered. The west approach centerline was also checked to stay more than 6 m clear in plan of the North Pool basin footprint in `Manhattan.sqlite` (`places-3`). A full conflict check against all infrastructure layers was outside this pass.

| Threshold | XYZ | Width | Existing packet |
| --- | --- | ---: | --- |
| Oculus east | `(-1448.751, -7829.505, -7.263)` | 6.60 m | `audit/model.sqlite` · `oculus-review-0`, concourse slab and passage thresholds |
| Oculus west | `(-1544.026, -7756.548, -7.263)` | 6.60 m | `audit/model.sqlite` · `oculus-review-0`, concourse slab and passage thresholds |
| Fulton station concourse interface | `(-1287.323, -7874.153, -0.266)` | 4.00 m | `audit/model.sqlite` · `concourse-v2-24`, Fulton Street (A,C,J,Z), OSM 512131394, indicative level −2 |
| Brookfield pavilion street-side proxy | `(-1777.018, -7622.399, 3.263)` | 3.00 m | `Manhattan.sqlite` · `sidewalks-v2-6527`, mapped sidewalk paving |

## Public sources

- The MTA opening notice documents the route and Dey passage dimensions. [New York State newsroom archive](https://apps.cio.ny.gov/apps/mediaContact/public/view.cfm?parm=16B69C1E-5056-9D2A-10A5C5E8920E655C)
- The Port Authority hub summary confirms the Brookfield connection. The C1 and C2 diagrams locate the Fulton connector and show the West Concourse level relationships. [Oculus Transportation Hub](https://www.panynj.gov/wtc/en/local/learn-about-wtc/oculus-transportation-hub.html) · [WTC elevator and escalator maps](https://www.explorewtc.com/content/dam/wtc/site-resources/maps/2023-update/pdf/WTC%20Elevators.Escalators%20%281%29.pdf)
- Brookfield's opening release supplies the nominal length and marble finish for the West Concourse. [West Concourse opening release](https://bpy.brookfield.com/generation/pdf/document-file.pdf?path=%2Fbpo%2Fpress-releases%2Fmajor-pedestrian-corridor-opens-world-trade-center-site-enhancing-downtown&token=33ezD4LcSLUtT4Qbf9ilTw)
- The pavilion architect and industry project profile place the public entrance at the Winter Garden's West Street side. The profile describes the escalator count and approximate depth. [Pelli Clarke & Partners](https://pcparch.com/work/brookfield-place) · [Metals in Construction pavilion profile](https://ominy.org/wp-content/uploads/2015/06/MetalsInConstruction_Spring14_Web.pdf#page=3)

## Output and verification

`downtown.jsonl` contains 50 products and 3,504 triangles. Each row is `[name, "#rrggbb", [[x,y,z],...], [[i,j,k],...]]`. Face indices start at zero within each product. The largest product has 256 vertices. Readback checked finite coordinates, index bounds and nondegenerate triangles.

Regenerate from the V2 directory with this single-threaded command.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ../.venv/bin/python fusion/downtown/build.py
```
