# Reading survey layers

These are offline build inputs. All coordinates use British National Grid metres relative to **474700 E, 174200 N**, with positive X east and positive Y north. The raw heights below are in Ordnance Datum metres. The Blender origin is at 42 m ODN. The ground and surface products have different capture dates. Avoid using this visualisation for surveying, wayfinding or engineering.

## Streets and buildings

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under the [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/), via [Geofabrik, Berkshire](https://download.geofabrik.de/europe/united-kingdom/england/berkshire.html). The derived database is provided here under ODbL 1.0.

The compressed JSON contains rows of feature type, OSM ID (negative for relations), selected tags, coordinate pairs and inner rings. The extract includes ways and parts extending beyond its 6 × 4 km window. The two extra building fields, base and top, are estimates sampled from LiDAR. They sometimes pick up a canopy or an adjacent roof. Small buildings and peripheral townscapes are approximate. OSM footprints 65410185, 97939355, 97939354, 97939352 and 97939357 locate the five offices in order. The local surveys indicate four levels above ground at all five offices.

## Earth and tree heights

Contains Environment Agency information © Environment Agency and/or database right, supplied under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The three 1 m composite sources are listed in References/Sources.csv. Their published WCS layers were sampled in EPSG:27700.

In relief.npz the row direction points north, the column direction east. Heights are centimetres. The region runs from (-4700, -1300) to (1300, 2700) at 10 m, district from (-1290, -810) to (1050, 1320) at 3 m, site from (-405, -360) to (345, 390) at 1 m. Crowns are candidate local maxima of the first return above terrain, with X, Y, prominence and first-minus-last return (both vertical fields in decimetres). Buildings, clusters, leaf loss and occlusion limit how accurately individual trees can be located.

To refresh the layers, run Construction/collect.py with a scratch directory as its sole argument. This downloads current releases, so refreshing may alter the scene. Keep the supplied snapshots for matching renders. All raw images and planning PDFs remain with their publishers. The site study uses original diagrams drawn from the geographic evidence.

## Distant landscape

The shared horizon covers the outside of the existing 6 × 4 km survey within a 16 × 16 km square centred on the campus. Bounds in EPSG:27700 are 466700–482700 E and 166200–182200 N. The original district, river banks and road cuts set the joining edge. The new geometry replaces the original approximate outer surface in the working Blender model and web viewer.

- Ground heights come from the Environment Agency 1 m composite digital terrain model, requested at 4 m spacing. The first-return surface comes from the 1 m composite DSM at 2 m spacing. Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Buildings, roads, railways, water, farms and woodland use [Berkshire](https://download.geofabrik.de/europe/united-kingdom/england/berkshire.html) and [Oxfordshire](https://download.geofabrik.de/europe/united-kingdom/england/oxfordshire.html) from Geofabrik. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The [transformation code](../horizon.py) and [source URLs and checksums](horizon.json) accompany the derived data. The survey dates vary. The downloads were made on 29 December 2026.
- The model uses an adaptive mesh with 7,747 ground triangles. On a 40 m check grid the median absolute difference from the smoothed terrain was 0.79 m and the 95th percentile was 3.31 m. This describes simplification error within the model. It does not establish survey accuracy.
- The atlas combines a north-up land cover map with 823 vertical profiles. The profiles project the nearest visible roofs and canopies in successive distance bands. They stay in world coordinates as the camera moves. Their location along each sightline is approximate and colours are illustrative. They are intended for distant campus views. They are unsuitable for identifying individual trees, measuring intervisibility or inspecting distant buildings close up.
- The two meshes in `horizon.npz` share `horizon.webp`. The export combines them in one draw within `reading.bin`. Ground sampling uses grid coordinates to avoid losing precision in the byte UVs. The portable renderer uses the same atlas at half resolution. There are no live map or survey requests.

### Optional refresh

Regular model builds use these saved files. To refresh, run `read_blend.py` first to capture the current survey edge. Then use the [construction environment](../README.md) from the Construction directory.

```sh
.venv/bin/python horizon.py .work/horizon --out .work/horizon-candidate
```

Review all three outputs together before replacing the files here and rebuilding the six-scene model. Source URLs are updated in place. Reuse the original cached tiles and county extracts for a matching edition. A refresh may change the skyline, and requires new stills. The separate archived film uses a different landscape.
