# Edge and Peak at 30 Hudson Yards

The extension depicts the Level 100 observatory and open-air cantilever, with
Skyline Seats connecting to Level 101 and an indoor floating stair to Peak.
The upper-floor study includes Peak's cocktail bar and two-tiered dining room.
Level 100 includes a skyline lounge, Skyline Bar, and an interpretation of
Reflections from the 2026 refit.

## Registration and integration

- The generator reads the existing `towers` packets for 30 Hudson Yards from
  `Manhattan.sqlite` in read-only mode. Its local origin in EPSG:32618 scene
  metres is `(-662.109593, -3123.686213)` after subtracting
  `(585000,4515000)`. The local +X and +Y unit axes in scene coordinates
  are `(0.87542920,-0.48334637)` and `(0.48334637,0.87542920)`.
- Level 100 walking datum is the measured existing deck top at scene Z
  **342.779 m**, or 335.300 m above the existing tower datum. The underside
  remains at **339.979 m**. Level 101 is estimated at **348.179 m**, rising 5.40 m
  from Level 100. The lower dining tier is 0.32 m below that.
- **With this extension loaded, suppress both existing tower packets
  `towers-125` (deck, `#82949d`) and `towers-126` (windscreen, `#9cbdcb`).**
  The existing opaque slab fills the new glass-floor opening and would overlap
  the new steel and pavers. Its vertical windscreen would occupy the same edge
  as the new canted panel lines. Both keys are dedicated to Edge. Keep the
  rest of the tower and surrounding city. If the old deck remains visible,
  the extension is best viewed alone until the packets are filtered.
- The detailed platform derives from the verified five-point source outline,
  clipped at the Level 100 facade. The exposed base polygon is about **602 m²**
  against KPF's published **about 697 m²**. The model preserves the source
  footprint instead of extending it to match the published area.
- The existing opaque tower shell crosses the two new thresholds. For a
  continuous walkthrough, open tower cladding and backing shell together.
  In tower-local coordinates the L100 opening is centred near
  `(0.65, 25.63)`, approximately 4.3 m along local X. The L101 landing
  crosses the east facade at about `(7.34, 33.55)`, spanning about 7.44 m
  along local Y. The interior mullions allow these breaks. The separate
  starter views can be rendered without cutting the facade. For interior views
  that need the city beyond the windows, section or restyle the opaque shell
  at the two levels. Check any cuts against the sloped and chamfered shell.
- RGB JSONL has no alpha or mirror materials. Glazing uses panel edges,
  clamps, seams and an open triangular aperture through the deck structure.
  Window frames carry the interior facade. The mirror treatment uses
  static colored geometric facets.

## Sources and interpretation

- KPF describes the cantilever, exterior area, attachment and windscreen
  panels. The model uses 79 panels, each about 2.74 m tall, and uses the
  6.6° outward lean from the opening press kit. Panel division along the
  inherited polygon is inferred.
  [KPF project](https://www.kpf.com/story/edge-30-hudson-yards)
  [KPF opening notes](https://www.kpf.com/news/edge-at-30-hudson-yards-opens)
  [Opening press kit](https://cdn.archilovers.com/projects/e84cee3b-3d54-4fba-b3da-945ff0ef5030.pdf#page=3)
- The steel, windscreen and glass-floor references are from the project
  engineer. The model's 20.9 m² triangular opening follows the publicly
  described size. Its position and internal joints are estimated.
  [schlaich bergermann partner](https://www.sbp.de/en/news/opening-of-the-outdoor-sky-deck-edge-in-nyc/)
  [Published glass-floor area](https://en.wikipedia.org/wiki/30_Hudson_Yards)
- The indoor observatory uses Rockwell's champagne metal, steel and floating
  stair vocabulary, and Edge's later public description of Reflections, a
  two-storey installation with more than 260 moving surfaces. The model
  places 272 static facets in the estimated gallery. The bar and thresholds,
  furnishings, circulation, exhibit position and floor boundaries are
  estimates based on public descriptions and photographs. Lower-level entry
  rooms, other immersive installations and back-of-house spaces are outside
  this study.
  [Rockwell Group](https://www.rockwellgroup.com/projects/edge)
  [Edge experience](https://www.edgenyc.com/experiences/)
  [Edge 2026 launch](https://www.edgenyc.com/news/edge-nyc-debuts-all-new-indoor-immersive-experience/)
- Peak's dark oak, champagne ceiling, warm glass chandelier, woven bronze
  screens, grey curved marble bar, and two-tiered seating follow published
  design references. Tables, lighting, furniture counts, and layout are
  representational. The model covers the main dining and cocktail rooms.
  [Rockwell Group](https://www.rockwellgroup.com/projects/peak)
  [Supper](https://www.suppermag.com/stories/projects/rockwell-group-unveils-peak-at-30-hudson-yards/)
  [Tao Group](https://taogroup.com/venues/peak-restaurant-edge-new-york/our-spaces/)
  [6sqft photography](https://www.6sqft.com/see-inside-peak-the-101st-floor-restaurant-coming-to-hudson-yards/)

## Reproduction and verification

From this directory run
`OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py`.
It writes `edge.jsonl` and `cameras.json` beside the script and validates
the serialized output. The mesh has 128 records, 95,461 vertices and 147,399
triangles. The largest record has 4,160 vertices. Validation checks coordinate
finiteness, color syntax, face indices, triangle area and the packet budget.
Six cameras cover the public gallery, Reflections, indoor stair, outdoor deck,
Peak dining and Peak bar. No render was produced.
