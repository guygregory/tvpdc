# Thames Valley Park Data Centre

Private 3D experiment. The current scene shows the existing Microsoft campus. The proposed data centre has yet to be modelled.

## Local preview

Install Git LFS and run `git lfs pull` after cloning. From the repository root run `python -m http.server 8000 --bind 127.0.0.1 --directory docs` and visit http://127.0.0.1:8000/.

## Publication

GitHub Pages is disabled. The intended source is main, /docs, with tvpdc.guygregory.com as the future domain. Check the scene and public assets before enabling publication.

## Original campus reference

The following notes and external links describe the original campus project and its releases.

# Thames Valley Park, Reading

[**Explore in 3D**](https://tvp.guygregory.com/) · [**Download the Blender model**](https://media.githubusercontent.com/media/guygregory/tvp-astra/main/ThamesValleyPark/Thames_Valley_Park.blend) · [**Read the site study**](ThamesValleyPark/References/Site_study.pdf)

An independent exterior study of the five buildings around the lake at Thames Valley Park. The model follows the approach from the western roundabout to Building 1, Microsoft’s UK headquarters. At the other end of the crescent, Building 5 has a glazed atrium, a planted entrance canopy, projecting sunshades and a pattern of small metallic tiles.

[![The five offices, paths and lake in the Thames Valley](docs/assets/overview.webp)](https://tvp.guygregory.com/#campus)

## Visit the campus

[Download the 45-second film in 1080p at 48 fps](https://github.com/guygregory/tvp-astra/releases/download/v1.4.0/Thames-Valley-Park-1080p.mp4) · [ProRes editing master](https://github.com/guygregory/tvp-astra/releases/download/v1.4.0/Thames-Valley-Park-1080p-ProRes-HQ.mov) · [See all nine shots and exact cut times](ThamesValleyPark/Cinematic/README.md) · [Open the live 3D tour](https://tvp.guygregory.com/)

The welcome screen and the [Building 1 preset](https://tvp.guygregory.com/#building-1) share a straight-on view of the main entrance. Portrait screens show more sky and foreground so both wings stay visible. Choose **Play cinematic** to start the 45-second tour with *Synergy in Motion*. The camera rises beside the freestanding Microsoft sign at the roundabout, then cuts to all five buildings around the lake. The camera and music share a clock. Select the speaker or press **M** to mute or restore the music.

Click or touch the scene to take control, or press Escape. Links to specific views open directly. Select the campus title to return to the welcome screen.

Choose **Explore in 3D** to start beside the Microsoft sign. Drag to orbit, right-drag to pan and scroll to zoom. On a touch screen, drag with one finger, slide with two or pinch. The camera button saves a clean image without the controls.

| Key | View |
| --- | --- |
| 1 | [Entrance sign and roundabout](https://tvp.guygregory.com/#entrance) |
| 2 | [Building 1 and the main entrance](https://tvp.guygregory.com/#building-1) |
| 3 | [Building 5 and the garden canopy](https://tvp.guygregory.com/#building-5) |
| 4 | [Fountain](https://tvp.guygregory.com/#fountain) · A water-level view from the sixth shot |
| 5 | [Barriers](https://tvp.guygregory.com/#barriers) · Watch cars enter and leave the rear car park |
| 6 | [Campus](https://tvp.guygregory.com/#campus) · All five buildings and the lake from the start of the second shot |

You can still open [Building 2](https://tvp.guygregory.com/#building-2), [Building 3](https://tvp.guygregory.com/#building-3) and [Building 4](https://tvp.guygregory.com/#building-4) directly.

**0** shows the whole campus. **G** opens the [two-lane barrier demonstration](https://tvp.guygregory.com/#barriers). Choose **Change view** to see the [approach in winter mist](https://tvp.guygregory.com/?weather=mist#lodge) or look across from [the woodland](https://tvp.guygregory.com/#woodland). Car colours, arrival times and queues vary on each visit. A following car waits until the arm has closed, moves up to the reader and waits for its own opening. Changing the camera keeps the same traffic in view. After dark, the demonstration uses daylight.

**C** starts or stops Cinematic. **O** toggles Auto orbit. **M** mutes the music. **H** hides or restores the controls. **Home** returns to the entrance. The arrow keys orbit, and **+** and **−** zoom. Select the title to return to the opening screen.

## Light, trees and traffic

The lighting menu offers daylight, golden hour, night, rain, winter mist and snow. [Live in Reading](https://tvp.guygregory.com/?weather=live#building-1) follows the local clock, sun position and season. It uses [Open-Meteo](https://open-meteo.com/) for current conditions at the campus. It never needs the visitor’s location. The browser keeps recent reports for short outages. If the service is unavailable the sun still follows local time and the menu reports the weather status.

Choose [Snow](https://tvp.guygregory.com/?weather=snow#fountain) to see the lake frozen and the fountain switched off. In Live in Reading the lake freezes below 0 °C and the fountain resumes at 0 °C or above. The river stays open.

At night, the ground floors of Buildings 1, 4 and 5 stay lit. The upper floors and the interiors of Buildings 2 and 3 stay dark. These [illustrative settings](docs/offices.js) apply to whole floors and leave entrance, path and street lighting independent.

During daylight one or two cars move through the grounds. After sunset the roads are quiet. Headlights respond to low sun and poor visibility. Street lamps, illuminated windows and reflections change with the light. Traffic is simulated. There is no live vehicle feed.

## Open in Blender

The [packed master](ThamesValleyPark/Thames_Valley_Park.blend) was made with Blender 4.5 LTS. It contains the textures, lighting environment and stereo score. A direct download should be about 97 MB. To clone the repository with the master and HDR files, install [Git LFS](https://git-lfs.com/) and run

```sh
git lfs install
git clone https://github.com/guygregory/tvp-astra.git
cd tvp-astra
git lfs pull
```

Read the opening notes in Blender’s Text Editor. Collection 00 holds the cameras and lighting. Collections 01–05 hold the office envelopes. Collection 16 contains the lodge and two moving arms. Collection 17 contains the entrance sign, rail, kerbs and planting. Collection 99 supplies the linked mesh library. **Summer foliage** in Scene custom properties selects full or bare deciduous trees.

The packed Blender timeline covers frames 1–1080 at 24 fps. The [48 fps film](ThamesValleyPark/Cinematic/README.md) includes an additional render halfway through each frame interval. The lake camera’s handle at 1081 matches the first aerial frame at 121. The five-second entrance shot plays between those views on each loop. Camera markers carry the cut. Scrub the timeline to inspect the animation. The website runs its own real-time version and needs no video file.

## Run the website locally

The complete GitHub Pages site lives in [docs](docs). From the repository root run

```sh
python -m http.server 8080 --directory docs --bind 127.0.0.1
```

Open [localhost:8080](http://127.0.0.1:8080/). Use HTTP so that the browser can load its modules, workers and geometry bundles. No build or API key is needed. The normal renderer is Three.js with WebGL 2. The viewer also includes a small WebAssembly software renderer. Browsers without either renderer can show the same nine scenes as a slideshow and open the six still views individually.

See the [construction and testing notes](ThamesValleyPark/Construction/README.md) for rebuilding the model, preparing web assets and verifying the gate motion.

## Sources and scope

- [Site study](ThamesValleyPark/References/Site_study.pdf) and [reference register](ThamesValleyPark/References/Sources.csv) with planning drawings, photographs and survey sources. Individual elevations, finishes, planting and circulation are interpretations. The study covers exteriors only. Its dimensions should not be used for survey work, navigation or engineering.
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See the [derived database and coordinate notes](ThamesValleyPark/Construction/Data/README.md).
- The [HD film’s extended landscape](ThamesValleyPark/Cinematic/Horizon/README.md) contains OS data © Crown copyright and database right 2026 under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- [Poly Haven material and sky credits](ThamesValleyPark/References/Materials.csv), CC0. [Three.js licence](docs/vendor/three-LICENSE.txt).
- *Synergy in Motion* is available as the [web MP3](docs/assets/synergy-in-motion-003352.mp3) and [48 kHz stereo WAV](ThamesValleyPark/Assets/Audio/Synergy-in-Motion.wav). The HD film, interactive tour and packed scene use the same 45 seconds of take 003352.
- Microsoft and its logo are trademarks of the Microsoft group of companies. Fonts and source brand documents are excluded. The title is finished artwork. Browser controls use locally installed Segoe faces when available.

An independent visualisation by [Guy Gregory](https://github.com/guygregory). This is not a Microsoft publication.
