# 3 World Trade Center public lobby

175 Greenwich Street. The model combines the Rogers Stirk Harbour + Partners ground-floor plan with the contemporary art installations. The plan locates the broad west reception area, its return wings, the central desk, and the lift banks deeper in the core. The room has a tall glazed perimeter and a lower luminous ceiling over the reception zone. The geometry includes the long black reception island and onyx screen, mesh-laminated wall panels, Sardinian gray granite paving, framed revolving entries, turnstiles, and stainless elevator doors.

## Sources

- [RSHP ground-floor plan and Joe Woolhead photos](https://world-architects.com/en/architecture-news/building-of-the-week/3-world-trade-center) for plan organization, reception wall and ceiling proportions, and elevator entrance detailing.
- [Cushman & Wakefield street-level plans, page 15](https://assets.cushmanwakefield.com/-/pmedia/262134/0/the-retail-at-wtc-brochure.pdf#page=15) for the public office lobby and surrounding retail limits.
- [Architectural Record opening report](https://www.architecturalrecord.com/articles/13480-world-trade-center-by-rogers-stirk-harbour-partners-officially-opens-in-new-york) and [McGrory Glass project notes](https://mcgrory.com/projects/3-world-trade-center/) for the desk and finish palette, mesh laminated glazing, and approximately 60 ft perimeter height.
- [World Trade Center art catalog](https://wtc.art/artwork/james-rosenquist/) and [Richard Rogers catalog entry](https://wtc.art/artwork/richard-rogers/) for the 46 × 17 ft James Rosenquist mural *Joystick* (2002). The geometry samples the catalog's [front image](https://wtc.art/wp-content/uploads/2023/08/artwork-james-rosenquist-joystick-2002-1.jpg) into flat triangle colors. The local reference copy is needed to regenerate it. Artwork remains credited to James Rosenquist.
- [Gagosian installation view and dimensions](https://gagosian.com/artists/frank-gehry/) and [Observer installation coverage](https://observer.com/2025/03/art-frank-gehrys-fish-on-fire-three-world-trade-center/) for Frank Gehry's *Untitled (Fish on Fire, Greenwich Street)* (2024), installed in 2025. Copper-colored scales and wire are a procedural interpretation frozen at one orientation.

## Alignment and assumptions

Coordinates use EPSG:32618 minus (585000, 4515000), metres, Z up. The west face is fitted to the Greenwich Street edge of read-only city packet `towers-127`. The local origin is (-1565.192, -7865.238, 3.285), with local north along the west edge from (-1565.192, -7865.238) to (-1549.594, -7809.274). The interior is set back from the existing façade, and the north wing tapers with the podium boundary. The assumed finish floor sits 14 mm above the base envelope's 3.271 m glazed sill.

The low ceiling height, interior wall offsets, mural and fish placements, exact circulation clearances, elevator and turnstile spacing, and furniture dimensions are estimates from the available plan and photography. The clear façade is represented by frames and door hardware, with the city shell supplying exterior glazing. The color-only format represents backlit stone and illuminated ceilings through pale surface colors. The modeled scope is the public hall and adjacent elevator approaches.

## Generate and validate

From this folder run `OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py`. Keep `mural.jpg` beside the generator. Output is `wtc3.jsonl` and `cameras.json`.

Verified 100,786 triangles in 149 records, maximum 8,100 vertices per record. Validated finite coordinates, zero-based indices, nondegenerate triangles, and containment in the tower podium ground footprint. Four camera center rays were checked against the output meshes.
