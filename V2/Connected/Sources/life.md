Only the 39 motor vehicles from this study appear in the second edition. The pedestrian scans in scans.md replace the original street figures.

# Manhattan V2 street life

Static meshes for 168 subjects in three clusters. SoHo is staged for the Broadway and Broome view from `(-533, -6646)` toward `(-503, -6644)`. Times Square and Grand Central add smaller groups around Seventh Avenue and the terminal approaches.

| Area | Yellow cabs | Other cars | Delivery vans | Cyclists | Pedestrians |
| --- | ---: | ---: | ---: | ---: | ---: |
| SoHo | 9 | 11 | 1 | 5 | 65 |
| Times Square | 4 | 5 | 0 | 1 | 31 |
| Grand Central | 4 | 5 | 0 | 1 | 26 |

## Coordinates and placement

- The Broadway and Broome centerline junction is approximately `(-532.9, -6644.0)`. The source reports 44 ft (13.4 m) for Broadway and 46 ft (14.0 m) for Broome, both with two travel lanes here. Broadway traffic heads south, against line order (`TF`). Broome traffic heads west, with line order (`FT`). Two-way segments elsewhere use the right side of the road for each direction. [NYC Street Centerline](https://data.cityofnewyork.us/d/inkn-q76z) · [Street Centerline field definitions](https://github.com/CityOfNewYork/nyc-geo-metadata/blob/main/Metadata/Metadata_StreetCenterline.md)
- The generator derives headings from the mapped centerline and tests the full clearance envelope against the NYC roadbed or mapped sidewalk, nearby building footprints, low geometry in the V2 street furniture layer, and other subjects. It reserves a 5 m radius at the camera and a sight area reaching the Haughwout frontage at 488–492 Broadway (BIN 1007227 in the local footprints). Lane offsets are estimates from mapped roadway widths. The scenes depict an illustrative moment with shared-lane cyclists and pedestrians on sidewalks. [NYC Roadbed](https://data.cityofnewyork.us/d/i36f-5ih7) · [Landmarks Preservation Commission designation](https://s-media.nyc.gov/agencies/lpc/lp/0017.pdf)
- Mesh coordinates are absolute local metres, EPSG:32618 minus easting 585000 and northing 4515000, with Z up. Each vertex samples `relief.elev` with `grade.npy`. The vehicle and cyclist contact datum is grade +0.20 m. The pedestrian contact datum is grade +0.16 m. Ground elevation comes from the project’s interpolated terrain. Vehicle and pedestrian meshes follow local slope.
- Collision and sightline checks cover the supplied roadbed, footprint, sidewalk and V2 street furniture inputs. Other independently authored scene layers and the assembled camera render were outside this check.

| SoHo subject | Street | Local centre XY (m) | Forward vector |
| --- | --- | --- | --- |
| Yellow sedan | Broadway | −543.12, −6664.54 | −0.533, −0.846 |
| Yellow minivan | Broadway | −512.90, −6616.47 | −0.532, −0.847 |
| Yellow sedan | Broome | −552.74, −6628.96 | −0.848, +0.530 |
| Delivery van | Broome | −566.88, −6625.55 | −0.848, +0.530 |
| Crossover | Broome | −499.32, −6660.79 | −0.866, +0.500 |
| Cyclist | Broadway | −550.47, −6676.22 | −0.533, −0.846 |
| Cyclist | Broome | −574.68, −6620.68 | −0.848, +0.530 |

## Estimated dimensions

Vehicle figures are nominal body length × width × height, in metres. Mirrors and taxi lights extend beyond the body. The minivan proportions use the Toyota Sienna as a size reference, and the delivery van uses a Transit-class size envelope. Models use simplified glazing, sculpted silhouettes, separate tread and hub geometry, light housings and mirrors. Cabs have amber roof lights and a circular front-door T. [Toyota Sienna dimensions](https://www.toyota.com/content/dam/toyota/brochures/pdf/2023/sienna_ebrochure.pdf#page=22) · [Delivery van dimension reference](https://www.truecar.com/compare/ford-transit-cargo-van-vs-toyota-sienna/sizing/) · [NYC TLC taxi markings](https://www.nyc.gov/site/tlc/passengers/your-ride.page)

| Subject | Estimated dimensions |
| --- | --- |
| Taxi sedan | 4.89 × 1.84 × 1.47 m |
| Taxi minivan | 5.15 × 1.99 × 1.76 m |
| Delivery van | 5.53 × 2.05 × 2.57 m |
| Sedan | 4.71 × 1.82 × 1.45 m |
| Crossover | 4.63 × 1.88 × 1.66 m |
| Bicycle | 1.14 m wheelbase, 0.70 m tyre diameter, 0.50 m handlebar span |
| Person | Approximately 1.66 m standing, with varied walking stride, clothing, bags and skin tones |

## Generate and verify

```bash
cd ~/Manhattan
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/life/generate.py
```

The generator reads `road.geojson`, `buildings.geojson`, `grade.npy`, `V2/street/center.geojson`, `V2/street/side-retry-*.geojson`, and `V2/street/furniture.jsonl`. It writes `life.jsonl` atomically. Each line is `[name,"#rrggbb",vertices,triangles]`. Parts with the same subject name use separate material packets and each packet uses zero-based triangle indices.

The generated output contains 1,426 packets and 415,590 triangles. The largest packet has 576 vertices. A separate readback verified finite coordinates, valid indices, nondegenerate triangles, and mapped surface containment. It also checked the exported subject footprints for intersections with one another, nearby footprints and street furniture, and the Haughwout sight area.
