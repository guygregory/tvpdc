# Construction and publication

The native scene and the website are usable as checked in. The steps below are for changing the model. Keep a copy of any hand edits to the master before rebuilding. The assembly script replaces its output file.

## Coordinate system

The local origin is British National Grid 474700 E, 174200 N, at 42 m above Ordnance Datum Newlyn. One unit is one metre. In Blender, X points east, Y points north and Z points up. Three.js rotates the root about X by −90°. A site point `[x, y, z]` therefore becomes `[x, z, -y]` in web coordinates.

[Data](Data/README.md) contains the fixed OpenStreetMap and Environment Agency survey inputs. The five footprints and heights are the basis of the geometry. Repeated bays, inferred returns and planting are adjusted against the [drawings and photo references](../References/Sources.csv). The neighbourhood and city are deliberately less detailed than the offices.

## Build the native master

Use Blender 4.5 LTS, Git LFS and a separate Python 3.12 environment. Fetch Git LFS objects first. The Python versions in [requirements.txt](requirements.txt) match the construction environment. Small ancillary labels use Noto Sans and Noto Sans Display when installed. The Microsoft lettering is already outlined in `Data/raceway.json`.

From this folder on Linux or macOS, with Blender on your path, run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt

python campus.py
python terrain.py
python facades.py
python civil.py
python lake.py
python sprays.py
python trees.py
python traffic.py
python city.py
python lodge.py
python gateway.py
python driving.py
python check_paths.py

blender -b --factory-startup -P stage.py -- --validate --out ../Thames_Valley_Park.blend
blender -b --factory-startup -P render.py
```

A separate environment with the official `bpy` 4.5.18 Python wheel can also run the two Blender scripts. For example, use that interpreter with `stage.py -- --validate --out ../Thames_Valley_Park.blend`. The two Python environments can use different NumPy versions. The last command, `render.py` with no frames specified, checks the packed scene and exits.

The build writes intermediate meshes to `.work`. Run the steps in order after a clean checkout. The project uses local assets and builds without a live weather feed. The packed cue is [Synergy in Motion](../Assets/Audio/Synergy-in-Motion.wav), 48 kHz stereo, exactly 2,160,000 sample frames. It uses the first 45 seconds of the [web MP3, take 003352](../../docs/assets/synergy-in-motion-003352.mp3) at its original speed.

## Make a change

| Files | Responsibilities |
| --- | --- |
| `sitegrid.py`, `campus.py`, `terrain.py` | Office coordinate frames, roads, paths, terrain, surface heights and kerbs |
| `facades.py`, `lettering.py`, `palette.py` | Individual elevations, roof details, raised signs and shared finishes |
| `civil.py`, `lake.py`, `city.py` | Site furniture, links, water, fountain and surrounding buildings |
| `trees.py`, `sprays.py` | Tree varieties, the belt of trees beside the lodge, shrubs, branch textures and placement |
| `gateway.py`, `railings.py` | SG-1, its gravel apron, the diamond-section timber rail and road markings |
| `lodge.py`, `driving.py`, `traffic.py`, `wheels.py` | Gate arms, paths, stops, vehicle geometry, steering and wheel rotation |
| `parking.py` | Assign contrasting body styles and colours across nearby occupied bays |
| `views.py`, `animate.py` | Six bookmarks, overview, lodge cameras, nine paired camera moves and synchronised audio |
| `stage.py`, `finishes_blender.py` | Native collections, Geometry Nodes, linked objects, lighting, shaders and packing |

The opening rise follows the entrance sign for five seconds. The kerb, road markings and timber rail share the curve defined by `sign_bend` in `campus.py`. The lawn extends from the lake to the kerb below the sign. The opposite verge and traffic island share the roadside grass. The entrance outline constrains the terrain heights and has no separate grass finish.

The next shot shows all five buildings. It picks up the camera position and speed of the closing lake shot. In these two aerial views, the `filmGrove` mesh screens the two empty car parks beyond Building 5. The viewer hides this mesh in Explore.

The road surface uses fine aggregate with continuous colour and relief across tile boundaries. `asphalt.py` bakes both `campus_asphalt` maps from the same seeded field. They are checked into `Assets/Surfaces`. To regenerate them, run `python asphalt.py` before building the packed model. The browser keeps the original `asphalt_02` slot in its material table. Run `python -c "import maps; maps.surfaces()"` to refresh that atlas without rebuilding geometry. The packed model uses the original bitumen texture only beneath the metal roofs.

Each set of nine yellow bars follows the road surface and meets the inner yellow line on either side. The last set splits around the traffic island. The parking pass preserves all 241 occupied bays and varies both the vehicle shape and paint within six metres, including across adjacent decks.

The Microsoft sign on Building 1 is a separate assembly. In `facades.py`, `headquarters_sign` hangs the lettering on two metal rails between the side walls of the recessed atrium. The plates and rail positions are estimated from the reference photograph. The rails clear the glass by about a metre.

The glass canopy projects over an open landing. The front edge of the revolving door is flush with the atrium glass at a depth of 4.05 m. The curtain wall has an opening for the drum and the interior backing is recessed behind it.

Buildings 1, 4 and 5 have recessed entrances. The two inner walls use matte silver panels between the floors and between inset window bays. Their panel widths follow the reference photograph and vary with the depth of the recess. Building 2 retains its curved drum and Building 3 has a flush entrance.

At each of the three recessed entrances, the vertical frames run continuously through the upper glazing to the roof. The top panes are twice the height of the row below at the centre and taper towards the sides. Building 4 has a pitched roof over the entrance. Buildings 1 and 5 have curved roofs.

The gate routes are sampled at 20 Hz. Each car brakes to a stop, waits 0.81 seconds and stays stationary for the 1.71-second lift. It moves off after a further 0.22 seconds. Closing begins 0.51 seconds after the rear of the car clears by at least 1.06 m. The descent lasts 2.05 seconds. The 126-second daytime circuit has its own timing. In the 90-second cinematic circuit the identical cars are 45 seconds apart, so the cut loops smoothly. The web player’s Barriers preset uses `docs/barriers.js` to schedule cars on the daytime route. It varies the gaps, picks from 12 paint finishes and sometimes sends a second car down the same lane. The second car stops 6.65–7.25 m behind the first, waits for the arm to close and then rolls up to the reader for a separate cycle. All three cameras share the same queue and clock.

Each moving saloon has four separate wheels. The rear axle follows the body heading and each front wheel turns along its own path. The distance each hub travels determines its rotation, using a nominal tyre radius of 327 mm. The effective radius varies by less than 0.7 mm to close a complete lap. Blender uses continuous angles for motion blur. The viewer stores the same angles modulo one turn so pausing, skipping and changing frame rate keep the wheels in sync.

## Refresh the website

Run the construction steps first so the terrain, routes, lamp and gate metadata are available. The exporter reads geometry and named placements from the packed master at frame 1, before the optional bevel modifiers. Preserve the custom object fields and material names when editing by hand.

```sh
blender -b --factory-startup -P read_blend.py
python occlusion.py
python maps.py
python woodland.py
python publish_geometry.py
```

The `campus`, `landscape` and `reading` bundles use gzip and a small directory of typed arrays. Geometry and camera data remain in site coordinates. The browser unpacks these arrays in workers. It chooses a subset of each mesh according to distance and screen size. The projected tree library has separate coverage for leaves and dormant wood. The WebGL shaders and the software renderer use the same palette, source meshes and motion data.

During web export, [splitter.py](splitter.py) replaces the four simple boxes on the entrance island with a moulded keep-left bollard. The two approach faces and yellow side panels light up with the streetlights. This step leaves the packed film scene unchanged.

For new bookmark images only, run

```sh
blender -b --factory-startup -P render.py -- --dest ../Renders/Bookmarks --width 1752 --samples 18 --frames -1
blender -b --factory-startup -P render.py -- --dest ../Renders/Bookmarks --width 3840 --samples 16 --title landscape
blender -b --factory-startup -P render.py -- --dest ../Renders/Bookmarks --width 1920 --samples 12 --title portrait
blender -b --factory-startup -P render.py -- --dest ../Renders/Bookmarks --width 4224 --samples 12 --title wide
blender -b --factory-startup -P render.py -- --dest ../Renders/Bookmarks --width 2080 --samples 24 --frames -3 -4 -5 -6 -7
python stills.py
```

The entrance still retains the photograph’s 4:3 aspect. The title uses the Building 1 bookmark. All three renders use the same camera position, direction and focal length. The 3840 × 2560 image matches the 3:2 reference. The portrait render extends the frame above and below the building, and the ultrawide render includes more of the scene at the sides. The browser selects one of the three files for the screen shape.

The Blender bookmarks for the entrance and five buildings remain available through direct web links. The web player shows Entrance, Building 1, Building 5, Fountain, Barriers and Campus. Fountain uses the midpoint of the sixth shot at 27.500 s. Barriers opens the lodge demonstration. Campus uses the start of the second shot at 5.000 s. The last three thumbnails come from the two matching film stills and `docs/assets/view-barriers.webp`, a capture from the rear car park showing two different cars waiting in the same lane.

The website runs the camera moves directly in the browser after the visitor chooses **Play cinematic**. The nine 1440 × 810 stills in `docs/assets/film` follow the same shot order for browsers without a renderer. Both versions start with the sign at the roundabout.

The browser replaces the preview spray at the aerator with 32 jets. `docs/fountain.js` traces droplets and splashes in site coordinates and uses the same 45-second clock as the camera. Both browser renderers use these positions.

## Web development and tests

From the repository root, serve `docs` locally. The checked-in renderer and Three.js bundle need no compilation. To rebuild the Three.js bundle with Node 22 or newer, run `npm ci --prefix WebTools` and `npm run vendor --prefix WebTools`. To rebuild the 3D software path install `ziglang==0.13.0` in the active Python environment, then run `npm run portable --prefix WebTools`. It is compiled from [portable.c](../../WebTools/portable.c) without external imports.

The viewer detects graphics support automatically. Add `?graphics=portable` to use software rendering, `?graphics=balanced` to try the mobile WebGL settings or `?graphics=high` for the larger shadow and reflection maps. The `weather` parameter accepts `day`, `sunset`, `night`, `rain`, `mist`, `snow` and `live`. Combine them with a camera fragment, for example `?weather=mist#lodge`.

```sh
node --test tests/site.mjs
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py --loop
```

The browser test starts a temporary local HTTP server, checks the controls and watches one complete music and camera cycle. It can also run against an existing server with `--url`. The test writes no movie.

## Publish on GitHub Pages

The editable site lives in [docs](../../docs) on `main`. GitHub Pages serves the root of the `gh-pages` branch, which contains only the contents of that directory. The domain is in [CNAME](../../docs/CNAME). The native scene and source HDR images use Git LFS outside the published site.

This repository publishes [tvp.guygregory.com](https://tvp.guygregory.com/). The earlier Fable site runs separately at [tvpfable.guygregory.com](https://tvpfable.guygregory.com/). If you change the custom domain in Pages settings, copy the resulting `CNAME` from `gh-pages` into `docs/CNAME` and update the canonical URL, sharing metadata, HTTPS redirect and documentation before publishing again.

After testing and pushing your changes to `main`, run the following from the repository root in a POSIX shell. This publishes the committed site directly from Git, leaves your working tree untouched and skips publication when the site is unchanged.

```sh
(
  set -eu
  git fetch origin refs/heads/main:refs/remotes/origin/main refs/heads/gh-pages:refs/remotes/origin/gh-pages
  revision=$(git rev-parse origin/main)
  site=$(git rev-parse "$revision:docs")
  previous=$(git rev-parse origin/gh-pages)
  test "$(git show "$previous:CNAME")" = "$(git show "$site:CNAME")" || {
    echo "Synchronise docs/CNAME with the live Pages domain before publishing." >&2
    exit 1
  }
  if [ "$site" != "$(git rev-parse "$previous^{tree}")" ]; then
    next=$(git commit-tree "$site" -p "$previous" -m "Publish viewer from $revision")
    git push origin "$next:refs/heads/gh-pages"
  fi
)
```

Check [Pages deployments](https://github.com/guygregory/tvp-astra/actions/workflows/pages/pages-build-deployment) and run `python tests/browser.py --url https://tvp.guygregory.com/ --loop` once deployment has finished.
