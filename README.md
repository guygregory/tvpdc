# Thames Valley Park Data Centre

Explore the proposed data centre at Thames Valley Park in Reading, Berkshire. This independent, unofficial study opens in **live 3D across the lake**, looking towards the illustrative 33 kV layout with vertical fins. Select **Before** to see the existing campus from the same camera.

[![Illustrative 33 kV layout, viewed across the lake at Thames Valley Park](docs/assets/overview.webp)](ThamesValleyPark/TVPDC.blend)

[Editable Blender model](ThamesValleyPark/TVPDC.blend) · [Modelling decisions](proposal/alignment/model.md) · [Planning evidence](proposal/README.md) · [Geographical review](proposal/alignment/README.md) · [Development guide](ThamesValleyPark/Construction/README.md)

## Run the viewer

From the root of a project checkout, run the following commands.

```sh
git lfs install --local
git lfs pull
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local viewer](http://127.0.0.1:8000/). The checked-in site runs over HTTP without a build or an API key. Only serve the `docs` directory. The research archive may contain personal information and third-party material.

For an offline copy, use Node 22 or later and run `npm ci --prefix WebTools` followed by `npm run standalone --prefix WebTools`. Open `.work/TVPDC-viewer.html` directly in a current browser. It includes the 3D assets, tour, fonts, stills and map. Only live weather and external links need the internet. The [development guide](ThamesValleyPark/Construction/README.md) includes the offline checks.

## Explore the site

- **Explore** includes the lake view, frontage, corner, entrance, cooling plant, power, generators, site plan and approach. The existing campus has its own bookmarks. Drag to orbit, right-drag or slide two fingers to pan, then scroll or pinch to zoom. The camera button saves a clean snapshot.
- **Before / Proposed** keeps your position, direction, field of view, weather and season. If the target layout would put the camera inside a building or below ground, choose to stay or compare from the lake.
- **Compare** switches between the existing campus, two illustrative power layouts and the submitted height envelopes. Try vertical fins or horizontal louvres with either power layout. The envelope view shows volumes with colour coding and omits the detailed architecture.
- **Map** follows the chosen layout. Inspect the boundary, demolition, levels, heights and source drawings. Return to the same camera or select a feature to visit it in 3D. The four summer photo stations use approximate directions and a perspective camera for orientation.
- **Tour** plays six real-time camera moves over 45 seconds, starting only on request. The proposal uses *Thames Valley Blueprint* and the five-office campus uses *Synergy in Motion*. Touch the scene or press Escape to take control. If 3D is unavailable the viewer offers matching still views and a map.

| Key | Action |
| --- | --- |
| 1–9 | Available Explore views in order |
| B | Switch between the existing campus and the selected proposal |
| Home or 0 | Lake overview |
| Arrow keys, + and − | Orbit and zoom |
| P | Open the map |
| C, M | Start or stop the tour, toggle its music |
| O, H, I | Auto orbit, hide controls, open the guide |

Use **Site plan** to trace the western entrance past the lodge and the eastern access to the substation. The illustrated open gates, raised barriers and 120 rpm cooling fans are indicative. All cars are parked. Only the existing campus shows the old roundabout sign and lowered entrance barriers.

In **Before**, look between Buildings 1–2 and 2–3 to see the covered walkways meet the rear paving. At the front, roads descend beside Buildings 1, 2 and 4 and turn right towards the undercroft shutters. The [model notes](proposal/alignment/model.md#existing-campus-access) explain the estimated levels.

Switching between **33 kV** and **132 kV** keeps the 33 kV landscaping, parking and frontage fixed outside the eastern substation and access road. This isolates the two power options for comparison. The [registered plans](proposal/review/DATA.md) retain their original symbols.

Both **Before** and **Proposed** look out over the same [distant landscape](ThamesValleyPark/Construction/Data/README.md#distant-landscape). It extends the detailed 6 × 4 km district with simplified survey relief, rooftops, woods and fields. The profiles are intended for views from the campus.

The lighting menu includes daylight, golden hour, night, rain, winter mist and snow. **Live in Reading** uses the local time, season and [Open-Meteo](https://open-meteo.com/) conditions at the site. It never requires the visitor’s location. In snow or below 0 °C in live mode, the lake freezes and the fountain stops.

Try [the existing campus](http://127.0.0.1:8000/?plan=existing#campus), [the 132 kV illustration with horizontal louvres](http://127.0.0.1:8000/?kv=132&facade=louvres#corner), [the height envelopes](http://127.0.0.1:8000/?plan=parameters#approach), [the parameter map](http://127.0.0.1:8000/?mode=map&plan=parameters#campus) or [the Thames Path viewpoint](http://127.0.0.1:8000/#location-photos-vp2).

## How to interpret the proposal

[Wokingham application 262274](https://planning.wokingham.gov.uk/FastWebPL/detail.asp?AltRef=262274) is an outline proposal with all matters except access reserved. The [source register](proposal/TVPDC-catalogue.xlsx) covers the council record and [consultation website](https://www.tvpdc.co.uk/) as captured on 28 December 2026. Check for later revisions and decisions.

The architectural drawings take priority for position, dimensions, levels and heights. The [rendered views](proposal/review/data/visual-references.csv) in the Design and Access Statement and on the consultation website inform appearance only. The two façade treatments and two substation examples are independent choices. The 33 kV illustration opens first. A December response describes an expected preference for 132 kV. The final arrangement is unconfirmed.

The model uses the [agreed alignment](proposal/alignment/README.md) with no shift from the published grid. The main and substation platforms are at 42.50 m and 45.00 m AOD. The 30.5 m height for the data halls includes the rooftop plant. The [model notes](proposal/alignment/model.md) explain differences between roof plans, the approximate boundary, existing office offsets, uncertain ancillary ground levels and the illustrative detailing.

## Project files

| Location | Purpose |
| --- | --- |
| [ThamesValleyPark/TVPDC.blend](ThamesValleyPark/TVPDC.blend) | Packed Blender 4.5 LTS model with four illustrations, submitted parameters and existing campus |
| [Construction](ThamesValleyPark/Construction/) | Model checks, read-only extraction, occlusion, web export and source tools |
| [docs](docs/) | Static viewer, WebGL 2 and WebAssembly renderers, locally hosted assets and linked map |
| [WebTools](WebTools/) | Three.js bundle and portable renderer build |
| [proposal](proposal/) | Document catalogue, private archive handling, drawing registration, review map and reproducible checks |
| [tests](tests/) | Scene, interaction, browser and fallback checks |

Git LFS manages the Blender files, HDR environments and archived videos. The original campus model, reference materials and historical media are retained in the repository for provenance. The live viewer runs without any video downloads.

## Publication

The GitHub Pages source for [tvpdc.guygregory.com](https://tvpdc.guygregory.com/) is `main` → `/docs`. The [custom domain](docs/CNAME) and all viewer assets are in that directory. The original planning files in `proposal/archive/` stay outside Git and the website. The model build and offline export run locally.

## Sources and scope

The study by [Guy Gregory](https://github.com/guygregory) has no affiliation with, or endorsement from, the applicant, site occupiers or planning authority. It presents approximate exterior views. Use the published documents for planning information. The model is unsuitable for surveying, navigation or engineering.

- [Existing campus references](ThamesValleyPark/References/Sources.csv) and [planning evidence and limitations](proposal/review/DATA.md). Rights in the original documents and illustrations remain with their owners.
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See the [derived database and coordinate notes](ThamesValleyPark/Construction/Data/README.md).
- Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The [archived extended landscape](ThamesValleyPark/Cinematic/Horizon/README.md) contains OS data © Crown copyright and database right 2026 under the same licence.
- [Poly Haven materials and skies](ThamesValleyPark/References/Materials.csv), CC0. [Three.js licence](docs/vendor/three-LICENSE.txt). [Manrope font licence](docs/map/fonts/OFL.txt).
- The four illustrations and the parameters view use the supplied [*Thames Valley Blueprint*](docs/assets/thames-valley-blueprint.mp3). The five-building campus keeps [*Synergy in Motion*, take 003352](docs/assets/synergy-in-motion-003352.mp3) and its [48 kHz stereo WAV](ThamesValleyPark/Assets/Audio/Synergy-in-Motion.wav). Both tours loop on the same 45-second camera interval. Both tracks are packed in the working Blender file.
