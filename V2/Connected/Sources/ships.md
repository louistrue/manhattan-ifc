# New York Harbor vessels

These four named vessels are modeled as a representative harbor scene. Hull length, beam and draft come from published vessel particulars. Exterior arrangements and paint use photographs and drawings as references. Deck levels, fittings, glazing divisions, lifesaving gear counts and below-water forms are visual estimates where measurements or a general arrangement were unavailable. The models include no surveyed interior, wake or live AIS position.

| Vessel | Modeled length × beam × draft | Center (latitude, longitude) | UTM grid heading | Placement |
| --- | --- | --- | ---: | --- |
| Staff Sgt. Michael H. Ollis | 97.54 × 21.34 × 3.96 m | 40.696500, −74.020800 | 032° | On the St. George–Whitehall approach, southwest of the Battery and west of Governors Island, inbound to Lower Manhattan |
| Lunch Box | 26.00 × 8.00 × 1.90 m | 40.716200, −73.971500 | 048° | East River northbound between DUMBO and the Williamsburg landings |
| Molly Pitcher | 33.22 × 9.75 × 1.83 m | 40.712300, −74.023200 | 092° | Lower Hudson eastbound from the Paulus Hook side toward Brookfield Place, on the Belford service corridor |
| Andrew McAllister | 29.87 × 10.36 × 4.88 m | 40.727000, −74.020500 | 203° | Lower Hudson southbound past the West Village, staged as a tractor tug in transit toward the Upper Bay |

The generator checks each entire mesh footprint against the project's projected land mask. Minimum shore clearances in table order are 346 m, 226 m, 428 m and 445 m. It also checks footprint clearance from 1 km around Liberty Island and 1.5 km around the reported Flight 1549 touchdown. The positions represent independent plausible transits. [NTSB investigation](https://www.ntsb.gov/investigations/Pages/DCA09MA026.aspx) · [Published touchdown coordinates](https://en.wikipedia.org/wiki/US_Airways_Flight_1549)

## Vessel references and modeling notes

- **Ollis** uses a broad double-ended hull, orange deckhouses, stepped loading decks, pilothouses and radar masts at both ends, central exhaust housing and side-transfer doors. Liferaft canisters and small davit-mounted rescue craft are represented geometrically. The 320 ft length and 70 ft molded beam are from the naval architect and shipyard. The 13 ft loaded draft is rounded to 3.96 m in the mesh. [Elliott Bay Design Group project and photographs](https://www.ebdg.com/statenislandferry) · [Eastern Shipbuilding class particulars](https://www.easternshipbuilding.com/%C2%AC%C2%ACeastern-shipbuilding-group-inc-launches-the-320-ft-sandy-ground-for-the-city-of-new-york-department-of-transportation-nycdot-staten-island-ferry-division/) · [NYC DOT route](https://www.nyc.gov/html/dot/html/ferrybus/sif-traveler-info.shtml)
- **Lunch Box** uses Incat Crowther's 26 m River-class particulars, including the 8 m design beam and 1.9 m maximum draft. It has twin navy hulls, a white passenger cabin, a dark window band, outside seating, a forward pilothouse and geometric name lettering. [Incat Crowther class specifications](https://www.incatcrowther.com/ships/ferries/commuter/ic16019/) · [NYC DOT feasibility study, Figure 12](https://home4.nyc.gov/html/dot/downloads/pdf/ferry-fuel-propulsion-feasibility-study.pdf#page=35) · [Godsfriendchuck's 2017 reference photo](https://commons.wikimedia.org/wiki/File:Ferry_Lunch_Box_May_2017.png) · [NYC Ferry East River route](https://www.ferry.nyc/routes-and-schedules/east-river/)
- **Molly Pitcher** uses Monmouth County's published 109 × 32 ft dimensions and 6 ft draft. WorkBoat gives a 31 ft beam. The model adopts the county figure and follows the launch-era photograph for the blue twin hulls, white two-level house, window bands and forward bridge. [Monmouth County particulars](https://www.visitmonmouth.com/PressDetail.aspx?ID=2192) · [WorkBoat vessel profile](https://www.workboat.com/passenger-vessels/ny-waterway-debuts-catamaran-ferry-molly-pitcher) · [WHYY launch-era photograph](https://whyy.org/articles/new-ferry-begins-service-between-belford-and-jersey-city-manhattan/) · [NY Waterway Belford route](https://nywaterway.com/BelfordHarborToPaulusRoute.aspx)
- **Andrew McAllister** uses the operator's 98 ft overall length, 34 ft breadth and 16 ft loaded draft. The operator also lists a 96 ft length. Its black and yellow-striped hull, red house, white trim, striped stacks and tire fenders follow the fleet photo. The model includes the forward escort winch, an aft work-deck winch, twin fire monitors and simplified azimuth-drive housings. The transit is an illustrative assignment. [McAllister Towing particulars and vessel photograph](https://www.mcallistertowing.com/our-fleet/andrew-mcallister) · [Vessel and New York operator history](https://tugboatinformation.com/tug.cfm?id=453)

## Output and reproduction

Each line in `ships.jsonl` is `[name, "#rrggbb", vertices, triangles]`. Every vertex is an absolute scene-local `[X,Y,Z]` in metres. X and Y use EPSG:32618 east and north with `[585000,4515000]` subtracted by Manhattan's `geo.ll`. Z is up and the waterline is Z = 0. Triangle indices are zero-based within the object. Color groups give the importer opaque mesh materials, including colored geometry for windows and lettering. There are 166 objects and 121,276 triangles across the four vessels.

Run from the Manhattan project root with the existing virtual environment. The lettering uses the local DejaVu Sans Bold font through Pillow.

```bash
cd ~/Manhattan
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/harbor/generate_ships.py
```
