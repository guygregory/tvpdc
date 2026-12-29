# How the data centre was modelled

**Independent visual study · 29 December 2026 · Wokingham 262274**

[Working Blender file](../../ThamesValleyPark/TVPDC.blend) · [Viewer and controls](../../README.md) · [Rebuild guide](../../ThamesValleyPark/Construction/README.md) · [Source register](../README.md)

The [outline application](https://planning.wokingham.gov.uk/FastWebPL/detail.asp?AltRef=262274) reserves all matters except access. Use the council record for revisions, conditions and decisions. This model illustrates possible exterior appearances. Its cameras, materials, shadows and tree cover are unsuitable for formal visibility, sunlight or planning assessments.

## Reading the six scenes

| Scene | What the comparison shows |
| --- | --- |
| Existing campus | The inherited five offices and landscape, with static barriers and parked cars. This is a model of an earlier site condition. |
| Submitted parameters | Heights on PP-0002 applied to the PP-0001 platforms. The taller hall and flue zones appear in teal. Pale green denotes offices and electrical, grey denotes support buildings and ochre denotes the substation, lodge and pressure station. The colours distinguish zones only. |
| Illustrative 33 kV | IP-0001, including the smaller compound, access and planting. The viewer opens on this example with vertical fins. |
| Illustrative 132 kV | IP-0002, including the larger compound and changed service drive and planting. |

Each illustrative layout is available with **vertical fins** and **horizontal louvres**. These are independent design choices. There is no evidence that one treatment goes with one connection. The [18 December technical response, §1.5](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=23E827C448134BA6AE74E4F2E8B2C432#page=2) reports an expected preference for 132 kV. The final choice remains unconfirmed.

Use **Before** and **Proposed** in the viewer to keep the same camera and light. If a new building or raised ground would enclose the camera, the viewer offers a shared overview first. A selected map feature can also set the camera. The summer photo locations are for orientation, with approximate viewing directions and perspective projection.

## Existing campus access

In **Before** the B1–B2 and B2–B3 walkways follow their original plan positions. A rear photograph of B2–B3 and the campus description supplied for this study show how the rear court meets the link at ground level. Both links use that relationship, with a vertical retaining face towards the lower road. The paving follows the slight change in finished floor level between offices.

The [undercroft approaches](../../ThamesValleyPark/Construction/undercrofts.py) follow the archived OpenStreetMap ways 146466732, 146466769 and 146466740 at B1, B2 and B4 respectively. Each curves right to a short level apron. The single-storey drop of 3.45 m is an estimate based on the inherited B1 and B2 approach levels relative to the office floors. The gradients, six-metre closed shutters, wall and glazing details are illustrative. Only the exteriors are modelled. B4's approach in the proposal scenes retains its earlier surface.

## Measurement basis

1. **Stated values** come from the architectural drawing labels. See the [height schedule](../review/data/heights.csv) and [plan register](../review/data/features.csv). References below are to page 1 of the named drawing unless specified. Most plans are R2-03. EX-0000 and typical sections PP-0300 are R2-02.
2. **Derived geometry** comes from registered plan linework and fills. The [GIS overlay](../review/data/site.geojson) and [floor comparison](floors.json) record the source digests. They preserve the separate drawings, including disagreements. The plans warn against scaling. Measurements from their shapes are approximate graphical extents.
3. **Interpretation** includes exterior articulation, equipment details, appearance and the connection back to existing terrain. [Design and Access Statement part 2](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB03C#page=11), PDF pp. 11–16, and the [consultation website](https://www.tvpdc.co.uk/our-proposals) provide secondary visual references. The [render register](../review/data/visual-references.csv) records the views used. No dimension, level or camera position was inferred from a render.

The [agreed registration](README.md) keeps the original eastings and northings, with **zero site shift**. In Blender one metre is one unit. The origin is British National Grid E 474700, N 174200, 42 m ODN. X points east and Y grid north. The 28.888° working rotation in [design.py](../../ThamesValleyPark/Construction/design.py) makes the frontage easier to construct. The exporter retains the original grid orientation. At display time Three.js maps Blender `[x,y,z]` to `[x,z,-y]`.

EX-0000 supplies the 50 m grid. EX-0001 and DM-0000 check the existing offices and the two links. The centres of Buildings 1–3 differ from the inherited model by about 0.56, 0.42 and 2.02 m respectively. The approximate application outline remains as published. The terrain cut extends locally to tie in the service drive. It has no effect on the plotted boundary or land ownership.

## Ground and heights

The [levels drawing](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=7927DFD5D62C4FDD9E89F6952AADE7CC) fixes the main platform at 42.50 m AOD and the substation at 45.00 m AOD. Local Z is the applicable platform level plus height above ground, minus 42 m. The [building heights drawing](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB02A) supplies the following comparison heights.

| PP-0002 element | Above ground (m) | Top AOD (m) | Local top Z (m) |
| --- | ---: | ---: | ---: |
| Data halls including screened roof plant | 30.5 | 73.0 | 31.0 |
| Generator flues | 30.5 | 73.0 | 31.0 |
| Administration and electrical areas | 22.5 | 65.0 | 23.0 |
| Backup generator building | 17.0 | 59.5 | 17.5 |
| Fuel cells | 16.5 | 59.0 | 17.0 |
| Ancillary plant and tanks | 10.0 | 52.5 | 10.5 |
| Substation | 7.5 | 52.5 | 10.5 |
| Security lodge and pressure reducing station | 3.0 | Unresolved | Estimated per footprint |

The detailed scenes use the printed heights for the main silhouettes. The top of the screen is at 73 m AOD. The fan housings sit below it. The compact lodge sits inside the parameter zone. The lodge and pressure station each use the interpolated ground at the centre of the corresponding plan area. Their surveyed levels remain unknown and the evidence table leaves them blank. These visual choices do not determine the legal meaning of the parameters.

## Building and roof

| Component | Drawing control | How it is represented |
| --- | --- | --- |
| Main building | IP-0001 and IP-0002, PP-0003, PP-0100–0102, IP-0100–0102 | The hall and electrical outlines span about 137 × 74 m together in the plan frame. Their subdivisions remain separate in the elevation and roof treatment. The shared shell follows IP-0001. Equivalent main outlines on IP-0002 differ by up to about 0.16 m, with the tanks differing by up to 0.29 m. Keeping the common elements fixed avoids apparent movement when switching layouts. |
| Lake frontage | IP-0001, PP-0003 fixed frontage, PP-0100 and the floor plans | Approximately 96 m across, with a bend and rounded end. The ground-floor reception uses the recessed PP-0100 outline. The upper glazing follows the illustrative plan. The registered frontage line is within 0.25 m of that outline in the saved drawings. This is an internal consistency check. The ±2 m frontage provision remains visible on the map. |
| Hall rooms | IP-0100–0102 | The Blender file contains four separate room solids per storey. From the substation end the ground floor has rooms 1, 4, 7 and 10, level one has 2, 5, 8 and 11 and level two has 3, 6, 9 and 12. Room footprints follow the floor fills. The internal vertical divisions are indicative. The browser displays the exterior. |
| Office and screen | Design and Access Statement §§3.5–3.6, part 2 PDF pp. 11–16, [part 3](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB03D#page=6) PDF p. 6 and [PP-0300](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB030) | A recessed entrance supports two upper office bands. Mullions, transoms, glass tint, column positions, service doors and screen spacing are visual interpretations. The vertical option combines pale fins with a dark roof screen. The horizontal option combines continuous curved bands with lighter louvres. |
| Cooling plant | PP-0002, PP-0103, IP-0103 | The tall plant is confined to the common roof area, about 6,880 m². Four banks, walkways and pipework indicate scale. The 288 fans turn at an illustrative 120 rpm. Equipment selection, numbers, distribution and operating speed remain open. |
| Backup plant | IP-0001, PP-0002, PP-0103, [Environmental Statement Vol. 2](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB06A#page=52) PDF pp. 52–53 | The block spans about 136 × 26 m. The emissions study describes 36 generators and a 0.7 m stack diameter. Four groups of three housings with three outlets apiece are an illustrative arrangement. The model uses the architectural 30.5 m flue zone. The 23 m dispersion input is a separate modelling assumption. |
| Side buildings and power | IP-0001, IP-0002 and [Design and Access Statement part 4](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB03E#page=8) PDF p. 8, §4.6 | Two fuel cell buildings, each about 18 × 90 m, are shown in both initial configurations. Possible later removal at 132 kV is unconfirmed. Five ancillary footprints support tanks and enclosures. The 33 kV and 132 kV compounds cover approximately 1,118 and 2,326 m². The switch rooms, transformers and other equipment within each compound are illustrative. |

**Difference between roof drawings.** About 11.7% of the IP-0103 chiller fill extends over the lower electrical zone on PP-0002. The model treats this strip of roughly 910 m² as a lower roof surface. It carries no extra bank or high screen. The stated 30.5 m includes plant. The discrepancy warrants checking against future detailed drawings. It establishes no planning breach.

## Ground, access and landscape

- [Site works](../../ThamesValleyPark/Construction/siteworks.py) cut the existing ground, paths and landscaping at a common edge. The new pads meet the original terrain triangles. The transitions, retaining wall sections, kerbs, material choices, local gradients and access tie-ins are approximate. The map carries the PP-0003 development lines and gas constraint. No underground service layout is inferred.
- Both illustrative layouts use the 72 IP-0001 bay outlines. The [parking diagram](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB03E#page=10), part 4 PDF p. 10, §4.8, gives 2.5 × 5 m typical bays, up to 16 short-stay and 20 long-stay cycle spaces. The illustrated scenes show eight accessible markings and follow the diagram's ten eastern charging symbols plus two near reception. The text gives 10% initially. [Other documents](../review/DATA.md) give conflicting numbers. Neither the number nor position of charging posts is confirmed.
- All vehicles are parked. The existing scene has 241, the illustrations keep 131 outside the works and place 19 in the drawn bays, and the parameters scene keeps only the 131 outside. The old roundabout monument, its lettering and gravel base, the entrance arms, Buildings 1–3 and the links within the works appear only in Before. The sign's omission is a visual assumption. Buildings 4 and 5, the wider estate, townscape, lake and fountain retain their original locations.

### Entrances, circulation and paths

The [access model](../../ThamesValleyPark/Construction/access.py) uses the IP-0001 vehicle loop, parking and perimeter in both illustrations. The 132 kV comparison substitutes the IP-0002 substation, service drive, emergency crossover and adjoining verge. This keeps small registration differences between repeated outlines from moving unrelated features. The two entrances tie into the curved edge of the existing park road. The two redundant junctions between them have continuous footway and verge, following the [December transport response, §§2.61–2.62](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=23E827C448134BA6AE74E4F2E8B2C432#page=9).

The [Design and Access Statement, part 4, §§4.1, 4.2 and 4.7](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB03E#page=3) informs the steel perimeter, lodge island, separate entry and exit lanes and nine pedestrian crossings. The western access shows raised barrier arms. The eastern entrance serves the substation and provides an emergency connection to the internal drive. Both show gates in the open position for visibility. The exact gate hardware, paint, kerbs, crossing positions, loading apron and cycle shelter are interpretations. The DAS shows clockwise circulation while the [Transport Assessment, pp. 31–32](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB05D#page=31) describes anticlockwise movement. Arrows distinguish the lodge lanes only.

### Planting, drainage and lighting

Both illustrations share 104 retained canopies and 89 new trees with identical positions, species, size and rotation. The 33 kV illustration has seven more trees where the 132 kV service road turns. The 132 kV illustration has three instead beside the turning head. The same comparison is used on the linked map.

IP-0001 and IP-0002 show 96 and 91 new tree symbols respectively. For a like-for-like comparison, the viewer retains the IP-0001 tree missing from the rear of IP-0002. This gives **96 and 92** modelled trees. Nine centres in each illustration move less than 3 m to clear roads, bays, paths, the fence, swales and lights. The registered drawings and the separate tree impact assessment keep their original counts.

The parameter scene keeps 117 model canopies inside the work area. These are model instance counts. Refer to the [existing context check](context.csv) and [tree evidence](../review/DATA.md) for the separate assessment. The working model also excludes legacy planting points over road surfaces. Each ground shadow map is regenerated.

Grassed swales and planted margins take their appearance and approximate position from [the drainage strategy, figure 9](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB06F#page=25) and the landscape illustrations. Channel depth, slope and planting density are indicative. The model makes no drainage capacity prediction. The [discussion of a green roof, §5.7.2](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB06F#page=30) leaves feasibility and structural loading for further study. The office roof follows the architectural plans without adding planting.

The [revised lighting strategy, Appendix B](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=8DEAC490731D43AF966CB4E8F575B312#page=22) shows the 132 kV layout. Its [registered symbols](lighting.json) give 59 on-site lights at 4 m, with warm white light at 2700 K. Section 5.2.3 lists 60. The illustration follows the plotted symbols, excluding the key. Some bases shift to clear circulation and fences. The 33 kV variant adapts the eastern row to its shorter drive, giving 54 lights. Brightness and shadows are for visual orientation only.

### Distant context

All views use the same [Environment Agency and OpenStreetMap landscape](../../ThamesValleyPark/Construction/Data/README.md#distant-landscape). The terrain follows the National Grid. Distant tree and roof profiles are grouped by direction and depth for performance. Their colours and the appearance of the skyline in different weather are illustrative. Use the registered photo stations and original visual assessment for evidence about visibility.

The archived evidence and full construction inputs stay outside the static website. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Original drawings and renders remain the property of their respective rights holders.
