# Reading survey layers

These are offline build inputs. All coordinates use British National Grid metres relative to **474700 E, 174200 N**, with positive X east and positive Y north. The raw heights below are in Ordnance Datum metres. The Blender origin is at 42 m ODN. The ground and surface products have different capture dates. Avoid using this visualisation for surveying, wayfinding or engineering.

## Streets and buildings

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under the [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/), via [Geofabrik, Berkshire](https://download.geofabrik.de/europe/united-kingdom/england/berkshire.html). The derived database is provided here under ODbL 1.0.

The compressed JSON contains rows of feature type, OSM ID (negative for relations), selected tags, coordinate pairs and inner rings. The extract includes ways and parts extending beyond its 6 × 4 km window. The two extra building fields, base and top, are estimates sampled from LiDAR. They sometimes pick up a canopy or an adjacent roof. Small buildings and peripheral townscapes are approximate. OSM footprints 65410185, 97939355, 97939354, 97939352 and 97939357 locate the five offices in order. The local surveys indicate four levels above ground at all five offices.

## Earth and tree heights

Contains Environment Agency information © Environment Agency and/or database right, supplied under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The three 1 m composite sources are listed in References/Sources.csv. Their published WCS layers were sampled in EPSG:27700.

In relief.npz the row direction points north, the column direction east. Heights are centimetres. The region runs from (-4700, -1300) to (1300, 2700) at 10 m, district from (-1290, -810) to (1050, 1320) at 3 m, site from (-405, -360) to (345, 390) at 1 m. Crowns are candidate local maxima of the first return above terrain, with X, Y, prominence and first-minus-last return (both vertical fields in decimetres). Buildings, clusters, leaf loss and occlusion limit how accurately individual trees can be located.

To refresh the layers, run Construction/collect.py with a scratch directory as its sole argument. This downloads current releases, so refreshing may alter the scene. Keep the supplied snapshots for matching renders. All raw images and planning PDFs remain with their publishers. The site study uses original diagrams drawn from the geographic evidence.
