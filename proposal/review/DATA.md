# Reading the TVPDC review data

**Private evidence review · Wokingham 262274 · 28 December 2026**

This independent study visualises an outline proposal at Thames Valley Park, Reading. All matters except access are reserved. Check the [council record](https://planning.wokingham.gov.uk/FastWebPL/detail.asp?AltRef=262274) for subsequent amendments and decisions. The study is unaffiliated with the planning authority and applicant.

The files are under `proposal/review/data` in the repository and under `data` in the portable review packet.

| File | Contents |
| --- | --- |
| [features.csv](data/features.csv) | One row per map feature. The stable ID matches the spatial collection. Rows give drawing or report, revision where applicable, PDF page, source title, position basis, units and publisher link. |
| [site.geojson](data/site.geojson) | Projected polygons, lines and points. The collection includes source digests, the registration results, model comparison and local origin in its metadata. |
| [heights.csv](data/heights.csv) | Ten height labels above proposed ground, applicable platforms and calculated top elevations. A blank means no supported value. |
| [alignment.csv](data/alignment.csv) | Demolition footprint centres relative to the current model, in metres, and intersection over union as a fraction. |
| [visual-references.csv](data/visual-references.csv) | Six distinct website images at eight published URLs, with observations and links to corresponding planning documents. Private archive paths identify the publisher copies. |
| [viewpoints.csv](data/viewpoints.csv) | Ten April baselines and four August comparison locations. Includes lens height, field of view, direction, photography date, sheet reference and caption discrepancies. |
| [context.json.gz](data/context.json.gz) | Separate, simplified context for the 6 × 4 km area. Coordinates are local decimetres. The outer extent is in local metres. |

## Evidence hierarchy

1. Use stated levels, heights, dimensions and labelled controls from the architectural plans. The PP series describes submitted parameters. The IP series shows examples. A proposal can have a parameter zone larger than an illustrated footprint. The two substation examples have their own service drive, parking, landscape and enclosure geometry.
2. Use the planning statement, technical reports and responses to clarify uses, access, tree removals and differences between documents. A comment or a reported preference does not establish an approved design.
3. Use rendered views from the planning documents and the [consultation website](https://www.tvpdc.co.uk/our-proposals) as **secondary visual references** for materials, articulated edges, glazing, plant screening and planting. Compare the vertical fins and horizontal louvres on PDF pages 14 and 16 of [Design and Access Statement part 2](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB03C). The façade sketches in the review explain the two treatments. Neither has a confirmed finish or a documented pairing with a particular substation.
4. The current campus, landscape and wider townscape are context. No rendered image, planting symbol, visual perspective or artistic choice supplies a measured dimension. No 3D asset or public website is changed by this review.

## Coordinates and accuracy

Use **OSGB36 / British National Grid, EPSG:27700** in a projected GIS such as QGIS. The spatial collection uses the older GeoJSON named CRS convention. It contains easting and northing in metres and is unsuitable for readers that assume RFC 7946 longitude and latitude. Confirm the CRS on import. Horizontal coordinates are rounded to centimetres for storage. That precision does not describe real-world accuracy.

The model origin is E 474700, N 174200, Z 42 m Ordnance Datum. Subtract the first two numbers from the coordinates for model X east and Y north. For a height above proposed ground, add the stated ground level and subtract 42 m to obtain the local top Z. All geometry in the collection is 2D. Heights attach only to the parameter features. The security lodge and pressure reducing station have stated heights but no identified platform on PP-0001. Their ground and top levels remain blank.

The location plan EX-0000 R2-02 provides fourteen grid lines at 50 m intervals. Per sheet, ten matching boundary segment centres determine a uniform scale, rotation and translation. The build checks 150 additional common segment centres per sheet. The largest residual is 0.049 m on DM-0000. These repeated strokes share a drawing origin, so the test checks the alignment of sheets. It cannot certify the underlying site survey. The red line is derived from an approximate Land Registry image. The architects call for a measured survey and caution against scaling drawings. Do not use this overlay for measurement, navigation or construction.

The three existing model polygons supply an independent check. Their centre differences relative to DM-0000 are 0.56 m, 0.42 m and 2.02 m for Buildings 1, 2 and 3. Keep the original registration and review the difference at Building 3. No adjustment has been made to the baseline. The register's local model path is relative to the repository root, at baseline revision 0140731.

## Layer conventions

| Layer | Interpretation |
| --- | --- |
| application | Approximate red-line boundary from EX-0000. The derived area rounds to the planning statement’s 5.4 ha. |
| campus / demolition | Five current office footprints and, separately, DM-0000 outlines for three offices and two links. Existing model footprints are solid in the viewer. |
| kv33 / kv132 | IP-0001 and IP-0002 R2-03. Each bay outline comes from the respective drawing. Each parking feature contains 72 rings. Tree symbols are indicative, with the existing canopy and illustrative planting separated. |
| parameters | PP-0002 R2-03. Height figures are the printed labels above proposed ground. The approval status and exact meaning of the height limits require verification. |
| zones / access | PP-0003 R2-03. The two development areas, fixed frontage and its ±2 m band, and markers at the two access arrows. The access markers are approximate. |
| grade / edge | PP-0001 R2-03. Two proposed ground platforms and nine existing edge levels. The latter have label centres only, with no precise survey marks. |
| constraints | Security fence, retaining walls and gas exclusion hatching. The illustrations use their own fence and wall lines. Gas hatching is from PP-0003. It cannot locate buried services. |
| impact | Four indicative stem positions from the revised arboricultural statement, PDF p. 85. The comparison with p. 87 and tables 2–3 on p. 24 identifies the extra removals. Group 1 is recorded separately in the notes without drawing a guessed extent. |
| photos | The August comparison sheets provide four camera coordinates. Arrows indicate reported directions. They make no assertion about visibility. |

## Items to carry into the next review

- **Substation.** Keep both examples. The [technical response, PDF p. 2, §1.5](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=23E827C448134BA6AE74E4F2E8B2C432#page=2) reports an expected preference for 132 kV. The 33 kV opening view is a comparison setting. No final choice is inferred.
- **Heights.** The planning statement describes an approximate 30.5 m maximum on PDF p. 12 and uses “>” in the table on p. 15. Use the drawing labels for comparison and keep legal interpretation open.
- **Parking and access.** The statement gives 7 active EV spaces. Transport assessment part 1, PDF p. 37 describes 2 accessible and 10 other spaces. Highway comments reproduced in the December response on p. 17 cite 18 spaces. The later response discusses the primary pedestrian entrance, motorcycle and car sharing provision, and the large vehicle manoeuvre on pp. 4–10. The map assigns no charging bay positions. The 3D illustrations follow the locations of the 12 symbols in the Design and Access Statement §4.8 diagram as one possible arrangement.
- **Trees.** The revised report cites R2-02 drawings while the mapped layouts are R2-03. Its published counts are 75 removed and 56 retained at 33 kV and 79 removed and 52 retained at 132 kV. Groups and hedges have separate counts. Do not count illustrative symbols as surveyed trees.
- **Photographs.** The council indexes the spring sheets as Figure 8 part 1, while the sheets say Figure 9. August sheet 14 has VP10 in the heading, with VP11 in both image captions. The location matches VP11 in the appraisal. April and August camera positions and lens heights differ. April VP8 and VP9 fall outside the current map extent. Their source coordinates are preserved in the table.
- **3D study.** The accepted model registration keeps the original grid and uses the two stated platform levels. The model uses estimated ground levels at the lodge and pressure station. The initial target is the browser viewer. Offline film rendering and public release remain outside this stage.

## Reproduction and credits

The repository contains the rebuild scripts under `proposal/tools`. The private review packet needs no build step. The source archive, publisher PDFs, website images and public submissions are excluded from this packet. Source links open the publishers’ copies and may change.

The context database is derived from the fixed campus inputs. Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The derived map database is provided under ODbL 1.0. Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The canopy texture uses filtered LiDAR returns. It does not constitute a tree survey. Manrope © The Manrope Project Authors, [SIL Open Font License 1.1](fonts/OFL.txt). Rights in external images, plans and reports remain with their rights holders.
