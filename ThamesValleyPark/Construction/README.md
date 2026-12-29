# Blender and browser workflow

Open [TVPDC.blend](../TVPDC.blend) with Blender 4.5 LTS. It opens on the illustrative 33 kV scheme with vertical fins, seen across the lake. Textures, daylight HDR and both tour tracks are packed. The historical [Thames_Valley_Park.blend](../Thames_Valley_Park.blend) remains unchanged. Check that Git LFS has downloaded both files.

The editable file can travel on its own. Media paths are relative to the model under `//Assets/` and `//Construction/Data/`. The existing campus and proposal share identical surface textures, so edits to a shared texture affect both.

Use the **Scene** selector to switch between the four combinations of power layout and façade, the submitted parameters and the existing campus. Blender's Text Editor contains **Start here · TVPDC** and **TVPDC · Model index.json**. See [model notes](../../proposal/alignment/model.md) for source drawings, the agreed registration, conflicting evidence and the limits of the study.

## Coordinates and editable collections

The local origin is British National Grid E 474700, N 174200, at 42 m above Ordnance Datum Newlyn. One unit is one metre. In Blender X points east, Y points grid north and Z points up. To locate a plan point, subtract this origin from the easting, northing and **absolute** AOD height. For a stated height above ground, first add the applicable ground level. Three.js applies one rotation at the root, giving `[x, z, -y]` in web world coordinates.

- In the proposal scenes, **00 · Study cameras** holds nine shared bookmarks and six timeline passes from [study_views.py](study_views.py). View a still by selecting its camera and using **Ctrl + Numpad 0**. Scrubbing the timeline restores the marked camera. The existing campus keeps its original visit from [visit.py](visit.py). Each tour lasts 1,080 frames at 24 fps.
- Collections 01–03 hold the lake elevation, halls and cooling deck. The twelve hall rooms are individually editable in Blender. The web export omits enclosed room solids and the glazing lining. Collections 04a and 04b share the shell and switch the blades, cladding, fascia and rooftop screen together.
- Collections 05–09 contain generators, fuel cells, tanks, the lodge and pressure station, and one of the two substations. Collections 10 and 11 hold the selected platforms, access and landscape. Both power options link the same **11 · Shared site works and planting** collection. The substation, its drive, associated lamps, kerbs and planting at the turning head stay with the chosen power option. The parameters scene substitutes coloured height zones for the detailed buildings.
- **12 | Approaches and links** belongs to the existing campus. Its ground patches, walkways and undercroft entrances export with the existing terrain and court. The ramps and rear landings have [illustrative levels](../../proposal/alignment/model.md#existing-campus-access).
- Collection names beginning with 20 identify retained cut surfaces and placements. The surrounding townscape, offices 4–5, fountain and sun are shared. **20 | Thames floodplain** contains **Horizon**, with the [surveyed relief and skyline sections](Data/README.md#distant-landscape) linked into all six scenes. Inspect the **Layer** and **Source** collection properties. An edit to a linked object affects every scene that uses it.
- In **Existing campus**, collections 01–05 retain all five offices. The entrance arms stay lowered and all 241 vehicles are parked. Both illustrated layouts retain 131 vehicles outside the work area and add 19 parked cars in the drawn bays. The parameter scene keeps the 131 outside only.
- Collection 99 holds linked source meshes. Keep it disabled for rendering. Geometry Nodes instances use placement vertices with `angles` and `scale` attributes. The scene property **Summer foliage** switches between bare branches and full crowns.

Preserve the `pack`, `scheme`, `section`, `detail`, `linked`, `prototype` and `instancer` properties and the names in [palette.py](palette.py) when editing. The indexed material table has a limit of 256 entries. The exporter reads meshes before optional bevel modifiers. A proposal object with `detail=2` stays in Blender. Edit the construction scripts and regenerate if a change affects the plan, heights, camera clearance polygons, tour paths or linked placements. Changing a material in Blender alone does not update the browser palette.

## Check the working file

Run from this directory. The following commands check the saved model without writing a Blender file or rendering frames.

```sh
blender -b --factory-startup -P build_proposal.py -- --check --out ../TVPDC.blend
blender -b --factory-startup -P prepare_tvpdc.py -- --check
blender -b --factory-startup -P render.py
```

An isolated Python 3.11 interpreter with the official `bpy==4.5.18` wheel can run the same checks. Replace `blender -b --factory-startup -P` with that interpreter and omit the extra `--` separator. The first check reopens all six scenes and verifies the original file digest, linked layers, packed media, vehicles, rooms, maximum heights, rotor motion and camera passes. The other two check the existing campus in isolation. The default invocation of [render.py](render.py) is a validation run.

## Rebuild the editable model

Skip this section when exporting existing Blender edits. To reconstruct the six scenes from the archived model and registered drawings, run the following from this directory. Use Python 3.12 for the construction dependencies and Blender's Python for the native file operations. Keep both output filenames unused. Neither Blender builder overwrites existing files.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
blender -b --factory-startup -P prepare_tvpdc.py -- --out .work/proposal/existing.blend
blender -b --factory-startup -P read_blend.py -- --file .work/proposal/existing.blend
.venv/bin/python model_proposal.py
blender -b --factory-startup -P build_proposal.py -- --out .work/proposal/candidate.blend
```

[prepare_tvpdc.py](prepare_tvpdc.py) retains the source mesh coordinates, removes moving traffic and retimes the original visit. [design.py](design.py) checks the saved planning overlay against the registration and floor reports. [model_proposal.py](model_proposal.py) builds named mesh groups using [centre.py](centre.py), [utilities.py](utilities.py), [siteworks.py](siteworks.py) and [access.py](access.py). The access model reads the [registered lighting plan](../../proposal/alignment/lighting.json). [build_proposal.py](build_proposal.py) imports these into a fresh file, shares the retained collections and checks the saved result. The private PDF archive is unnecessary for this rebuild.

Run [model_proposal.py](model_proposal.py) against the extraction of `existing.blend`. It takes the proposal surfaces first. Then [undercrofts.py](undercrofts.py) prepares the local repairs, the list of original terrain triangles to remove and the two walkway clearance footprints. The Blender builder verifies the original face positions, removes the suspended walkways and obsolete kerbs, and fits the new work exclusively to **Before**. Re-extract `existing.blend` before repeating that step.

Keep [the supplied proposal MP3](../../docs/assets/thames-valley-blueprint.mp3) in place. The builder packs it once and shares it across all five proposal scenes. Before keeps the original WAV. The Geometry Nodes rotation uses the scene clock, a common 120 rpm and individual starting angles. The browser exports the impeller mesh once and rotates its 288 placements from elapsed time in one instanced draw. This speed is illustrative.

Check the candidate before adopting it as `../TVPDC.blend`. Rebuilding from the original source bypasses subsequent hand edits. To stage an export directly from a candidate, give [read_blend.py](read_blend.py) the corresponding `--file` path.

## Export to the web

Use the Python 3.12 environment above, or create it using the first two commands below. A normal export reuses the checked-in texture atlases. It requires no procedural site rebuild, online service or movie render.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
blender -b --factory-startup -P read_blend.py
.venv/bin/python occlusion.py
.venv/bin/python publish_geometry.py --out .work/stage
```

1. [read_blend.py](read_blend.py) extracts the existing scene and each shared proposal mesh once. It writes geometry, instance transforms, bookmarks and camera schedules under `.work/export`.
2. [occlusion.py](occlusion.py) uses Embree to bake short-range occlusion. It separates alternative scenes to avoid casting shadows from hidden structures. Run it after extracting geometry changes.
3. [publish_geometry.py](publish_geometry.py) sorts detail levels, tiles terrain, samples camera clearance, quantises positions and compresses the data. [insets.py](insets.py) joins the distant ribbon windows to their wall edges to avoid competing surfaces. [maps.py](maps.py) and [proposal_maps.py](proposal_maps.py) generate ground shadows and lamp fields for each layout. [splitter.py](splitter.py) preserves the original entrance bollard detail.
4. Review and copy the ten staged files together to [docs/assets](../../docs/assets/). They are `campus.json`, `campus.bin`, `landscape.bin`, `reading.bin`, `proposal.bin`, `horizon.webp`, `grounds.webp` and the three `grounds-{kv33,kv132,parameters}.webp` maps. Omitting `--out` writes directly to that directory. There is no deployment step.
5. From the repository root, run `proposal/.venv/bin/python tests/study_stills.py --graphics high --out docs/assets` after updating the model or cameras. This captures the 54 matched views, the original campus bookmarks, their thumbnails and the remaining Before tour stills from the browser. Use `--only kv33-fins --views 0 1` to check just two images in the default staging directory. Rebuild the offline copy after site changes.

The original construction modules remain useful for understanding local coordinates and the authored detail. [Data](Data/README.md) holds the fixed map and survey inputs. The procedural tools use intermediate files under `.work/site`. [stage.py](stage.py) assembles separate study files from those intermediate packs. It is outside the standard working-model export. [traffic.py](traffic.py) and [parking.py](parking.py) deal only with parked vehicles. The historical film and production notes stay outside the site.

## Browser architecture

- [app.js](../../docs/app.js) opens the 3D viewer, manages the tour, weather, controls, history and stills fallback. [visit.js](../../docs/visit.js) defines the tour stops and converts map features to camera poses.
- [scene.js](../../docs/scene.js) chooses WebGL 2 or the portable WebAssembly renderer. [decode.js](../../docs/decode.js) unpacks the four geometry bundles in workers. [world.js](../../docs/world.js) handles instancing, visibility and detail selection. [scenarios.js](../../docs/scenarios.js) picks the active layers and evaluates camera obstructions. Both renderers share the same data and [camera controls](../../docs/navigation.js). The horizon travels in the existing Reading bundle. Both renderers use one main pass draw for the entire distant landscape and omit it from shadows and reflections. Each tour pass keeps a stable near plane to improve depth precision at the flues, side buildings and roof screen. Free exploration adapts the near plane to preserve close views.
- [lighting.js](../../docs/lighting.js), [weather.js](../../docs/weather.js) and [fountain.js](../../docs/fountain.js) handle the environment. [score.js](../../docs/score.js) unlocks sound only on request, selects the cue by layout and ignores delayed downloads after a change of scene. A blocked audio device still allows a silent tour.
- [site-map.js](../../docs/site-map.js) loads the same-origin map on demand. The parent accepts scenario keys and feature IDs from its own map frame. It gets coordinates from a generated lookup. It suspends rendering while the map is open. The [proposal guide](../../proposal/README.md) explains how to regenerate the map.

Set `?graphics=portable`, `?graphics=balanced` or `?graphics=high` to exercise a particular path. Use `weather=day|sunset|night|rain|mist|snow|live`, `mode=map`, `plan=existing|illustration|parameters`, `kv=33|132`, `facade=fins|louvres` and a camera fragment such as `#campus`, `#frontage`, `#power` or `#location-photos-vp2`. Missing graphics support falls back to a lower tier.

## Local tests

From the repository root, use Node 22 or later and the Python environment in the [proposal guide](../../proposal/README.md). Install the required Playwright browser and system libraries first. The tests use an ephemeral loopback server.

```sh
node --test tests/site.mjs
proposal/.venv/bin/python proposal/tools/viewer.py --check
proposal/.venv/bin/python tests/browser.py --loop
proposal/.venv/bin/python tests/browser.py --engine webkit
proposal/.venv/bin/python tests/browser.py --engine firefox
```

The Node tests check the exported geometry, including continuity at the survey boundary, shared planting across voltage changes, placement against road and parking triangles, access gradients, the old sign, lamp counts, the depth buffer and moving fans. The browser checks exercise the map link, viewpoint changes, mobile controls, snapshots, tour and fallback. Firefox needs a functioning audio output or a local virtual sink for the sound assertions. The optional `--loop` follows a complete 45-second cycle. `--graphics balanced` and `--graphics high` exercise WebGL.

## Offline copy

The [single-file builder](../../WebTools/standalone.mjs) bundles the same viewer with an explicit list of resources. Run these commands from the repository root.

```sh
npm ci --prefix WebTools
npm run standalone --prefix WebTools
proposal/.venv/bin/python tests/standalone.py
proposal/.venv/bin/python tests/standalone.py --engine webkit
proposal/.venv/bin/python tests/standalone.py --engine firefox
```

Open `.work/TVPDC-viewer.html` directly, or pass an absolute output path after `--` in the npm command. Keep this file outside `docs`. The test rejects every external request. It opens the file from disk in WebKit and Firefox and supplies the identical document from memory in Chromium, where local file URLs may be disabled. Use `--graphics high` in Chromium for a separate WebGL 2 check. The map works offline even in stills mode. Live weather and publisher links still need a connection.

## Renderer builds

To rebuild the checked-in renderer after changing its source, run `npm ci --prefix WebTools` and `npm run vendor --prefix WebTools`. The portable build uses `python -m pip install ziglang==0.13.0` in an active environment followed by `npm run portable --prefix WebTools`. The WebAssembly module has no external imports.

Serve only [docs](../../docs/) locally. The GitHub Pages source for the custom domain is `main` → `/docs`. Keep draft research, archived media and the native model out of web assets.
