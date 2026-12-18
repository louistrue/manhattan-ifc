# US Airways Flight 1549 · N106US

Airbus A320-214, January 15, 2009, Hudson River off Weehawken and Midtown Manhattan. The mesh depicts the aircraft still moving through the water immediately after first contact. The exits remain closed at this point in the reconstruction.

## Placement

The NTSB Aircraft Performance Study records first water contact at **15:30:43 EST**, **40°46′16.78″ N, 74°00′20.50″ W** (40.77132778°, −74.00569444°), based on the Pier 88 video. It reports **209.9° true heading**, **210.7° true ground track**, **9.5° nose-up pitch**, **0.4° right roll**, **125 KCAS**, and **126 kt computed groundspeed** at contact. [NTSB Aircraft Performance Study, p. 19](https://www.exosphere3d.com/pubwww/pdf/flight_1549/ntsb_docket/431658.pdf#page=19) · [NTSB docket copy](https://data.ntsb.gov/Docket/Document/docBLOB?FileExtension=.PDF&FileName=Aircraft+Performance+13+-+Factual+Report+of+Group+Chairman-Master.PDF&ID=40322563#page=19)

The scene uses the reported heading and roll. It places the aircraft datum 13 m ahead of the modeled aft-belly contact point, then advances it another 19 m along the reported track. The 19 m advance is a scene choice consistent with roughly 0.3 seconds at touchdown speed before allowing for deceleration. Post-contact pitch is estimated at 6° nose-up and the fuselage datum is 1.93 m above water. The pitch, immersion, displacement and timing of the modeled port-engine separation are illustrative. The contact point projects to local **(−1088.4113, −1151.7156)**, and the modeled datum to **(−1104.3250, −1179.4772)**.

## Aircraft and water

- The fuselage uses the A320's 37.57 m overall length and 3.95 m fuselage diameter. The wing planform uses the 34.10 m span of the wingtip-fence configuration, and the tailplane spans approximately 12.45 m. Wing sections, hinge lines and fairings are procedural approximations. [Airbus A320 Aircraft Characteristics, June 2024, §2-2](https://www.aircraft.airbus.com/sites/g/files/jlcbta126/files/2024-06/AC_A320_0624.pdf)
- N106US wore the older US Airways scheme with a dark navy upper fuselage and fin, gray lower body, narrow red and pale stripes, serif fuselage titles, and stylized flags. The paint colors, typography, window and door geometry, registration and stencils are reconstructed from reference photos. The lettering, panes and markings are colored triangles so they survive a texture-free import. [Colin Brown's photograph of N106US, April 2008](https://commons.wikimedia.org/wiki/File:N106US_-_Airbus_A320-214_-_US_Airways_(cropped).jpg) · [N106US on December 26, 2008](https://www.jetphotos.com/photo/6458067)
- The landing gear is retracted and the wing depicts CONF 2 slats and flaps. The left CFM56-5B4/P separated during ditching, so its exposed pylon is visible and the detached engine is treated as submerged. The right nacelle includes the intake, duct, all 36 fan blades, spinner and exhaust. Lower aft skin buckling is stylized from the investigation findings. Detailed tear boundaries, internal damage and individual fan-blade dents are outside the model. [NTSB AAR-10/03, §§1.12, 1.15.5 and 1.17](https://www.ntsb.gov/investigations/AccidentReports/Reports/AAR1003.pdf) · [FAA accident summary](https://www.faa.gov/lessons_learned/transport_airplane/accidents/N160US) · [CFM56-5B training reference](https://studylib.net/doc/27063667/dokumen.tips-cfm56-5b-basic-engine-operation)
- Separate low foam, broken spray sheets and droplets mark the aft-body and nacelle disturbances. The seeded spray pattern is illustrative. Underwater aircraft vertices are retained for the host river surface to occlude. The water datum is the scene's **Z = 0**.

## Build and import

From `~/Manhattan` run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/flight/generate.py
```

The generator uses the project `geo.ll` conversion and local fonts shipped by Debian/Ubuntu's DejaVu font package. It writes `flight.jsonl` atomically. Each record is `[name, "#rrggbb", vertices, triangles]`. Vertices are absolute local metres in EPSG:32618 minus (585000, 4515000), with Z up. Triangle indices are zero-based and local to each record.

The generated file contains 103 records and 226,664 triangles. The largest record contains 5,976 vertices. Validation checked record shape, color syntax, finite coordinates, index bounds and nondegenerate triangles. Two runs produced the same SHA-256, `91087f80583bf19542dcd3411385629d4a33ca7dd4caf39a80a09f5d76e79952`.
