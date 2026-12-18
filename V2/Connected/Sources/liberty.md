# Statue of Liberty and Liberty Island

`liberty.jsonl` contains the monument, Fort Wood, the grounds, both piers, and the principal visitor buildings. Each line is `[name, "#rrggbb", vertices, triangles]`. Vertices are absolute scene-local metres, with easting and northing in EPSG:32618 minus `[585000, 4515000]`, Z up, and scene water at Z = 0. Face indices are zero-based and local to the line.

The generated file contains 275 objects, 444,443 triangles, and at most 5,622 vertices in any record. The sculpture accounts for 355,000 triangles.

## Sources and attribution

- **Sculpture mesh:** “Statue of Liberty 3D Scan” by **Metron3D**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via Sketchfab and Objaverse. The Metron E scan captures a physical replica, including the folds, raised hand, tablet, and crown, and has about 1.04 million source triangles. This version removes the replica pedestal, welds and decimates the surface, rotates and scales the sculpture, and assigns copper patina and gold colors. Keep this attribution with downstream releases. [Original Sketchfab record](https://sketchfab.com/models/8e808365b5a6453497826b114b02f155) · [Zenodo archive](https://doi.org/10.5281/zenodo.10355435).
- **Monument dimensions and appearance:** The National Park Service records 46.05 m from base to torch, 92.99 m from ground to torch, a southeast-facing statue, and a gold-leaf flame. The pedestal and Fort Wood are original reconstructions using mapped outlines, with the ashlar, stepped base, cornices, and upper gallery interpreted from the Historic American Engineering Record, especially the south elevation, Fort Wood elevations, and pedestal section. [NPS Statue Statistics](https://www.nps.gov/stli/learn/historyculture/statue-statistics.htm) · [Library of Congress HAER NY-138](https://www.loc.gov/item/ny1251/).
- **Island plan:** © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright). The bundled XML is a frozen bounding-box extract. It supplies the coastline, fort and pedestal geometry, plazas, paths, planting outlines, tree points, gardens, accessory buildings, and pier polygons. The west dock is the public ferry landing. Tree species and forms, surface colors, pier superstructure, and pavilion facades are modeled approximations. [OpenStreetMap](https://www.openstreetmap.org/#map=17/40.6900/-74.0450) · [NPS Liberty Island Cultural Landscape](https://www.nps.gov/articles/000/stli-liberty-island-650003.htm).
- **Island elevations:** Public 2017 NYC topobathymetric bare-earth LiDAR, tile `be_NYC_019.tif`. The included 2 m crop was sampled in scene coordinates from the published State Plane raster. The generator smooths the crop and interpolates it onto a 12 m triangulated grid, used for the ground and landscape surfaces. The median of LiDAR samples in the Fort Wood apron gives the modeled monument ground at Z = 4.78 m. The scene uses NAVD88 land elevations in metres and a water plane at Z = 0 as a visual convention. No tidal correction was applied. [NOAA InPort record](https://www.fisheries.noaa.gov/inport/item/64732) · [NYS tile](https://gisdata.ny.gov/elevation/DEM/NYC_TopoBathymetric2017/be_NYC_019.tif).

The NPS documents a full-scale scan of the original monument. A reusable full-scale exterior mesh was not located, so details and proportions beyond the calibrated scale can vary from the actual statue. The sculpture sits at the mapped pedestal centroid `(-4266.871, -10299.014)`, faces roughly 146.4° clockwise from UTM grid north, and reaches Z = 97.77 m. The terrain is intended for visualization and the pedestal, fort, and pier geometry represents the visible exterior. [NPS Heritage Documentation Programs](https://www.nps.gov/articles/000/statue-of-liberty-tour.htm).

## Reproduce

Run from `~/Manhattan`. The workspace virtual environment supplies NumPy, SciPy, Shapely, mapbox-earcut, pyproj, and orjson. Install the pinned decimator into the Liberty folder if `.deps` is absent.

```bash
uv pip install --python .venv/bin/python --target V2/liberty/.deps --no-deps fast-simplification==0.2.0
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/liberty/generate.py
```

The generator uses the bundled `island.osm`, `terrain.npz`, and `metron.glb`. To regenerate the compact terrain crop, download the linked NYS tile and run `.venv/bin/python V2/liberty/sample_dem.py /path/to/be_NYC_019.tif` from the same directory. Cropping uses Pillow and system libtiff to read only the relevant raster tiles.

For integration, use the Liberty Island ground, buildings, vegetation, monument, and piers in place of overlapping generic city geometry. The mesh includes the shoreline down to the water; use the existing scene's water surface.
