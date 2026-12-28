# Reading horizon for the HD film

Shots 2, 8 and 9 in [v1.1.0](https://github.com/guygregory/tvp-astra/releases/tag/v1.1.0) use an extended 3D landscape. The views across the five buildings and the lake look east and southeast towards Woodley and Earley. The rooftop camera looks southwest across Earley towards southern Reading. The background follows those sightlines.

The terrain uses six OS Terrain 50 tiles from the May 2026 edition, SU66, SU67, SU76, SU77, SU86 and SU87. It meets the existing [campus relief](../../Construction/Data/README.md) over a 100 m transition. Elevations share the campus origin at 474700 E, 174200 N, 42 m above Ordnance Datum Newlyn. The mesh extends up to 10.6 km from the origin.

The film uses 67,124 simplified building footprints and 198,969 tree crowns. Building heights come from mapped heights or floor counts where available. The rest use estimates by building type and area. Roof shapes, colours and individual tree positions are illustrative. Mapped woods, hedges, roads, water and buildings constrain the planting.

## Rebuild the distant landscape

In a Python 3.11 environment, start at the repository root and use a separate working folder. The script downloads the OS grid archive and the Berkshire map extract on the first run.

```sh
python -m pip install requests numpy==1.26.4 scipy shapely==2.1.2 pyproj osmium rasterio==1.4.4
repo="$PWD"
work="$(mktemp -d)"
cd "$work"
python "$repo/ThamesValleyPark/Cinematic/Horizon/derive.py"
```

The output is in `district/`. [Source checksums](sources.json) identify the editions used for the film. The publishers update their download links in place. To use saved editions, place `os50.zip` and `berkshire.osm.pbf` in the working folder before running the script.

To inspect the result, fetch the Git LFS model and run this command from the same working folder with Blender 4.5 LTS on the path.

```sh
blender "$repo/ThamesValleyPark/Thames_Valley_Park.blend" --python "$repo/ThamesValleyPark/Cinematic/Horizon/attach.py"
```

The script opens the view at frame 121 and adds the geometry in memory. Frames 841 and 961 start the other two views. The HD edit uses depth to merge these moving backgrounds with the existing foreground and fountain. The web viewer and the packed project do not load these meshes.

## Sources

- Contains OS data © Crown copyright and database right 2026. [OS Terrain 50](https://osdatahub.os.uk/downloads/open/Terrain50) under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [Geofabrik, Berkshire](https://download.geofabrik.de/europe/united-kingdom/england/berkshire.html). The map-derived data are available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). [derive.py](derive.py) describes the transformations.
- Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
