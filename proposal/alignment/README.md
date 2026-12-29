# Geographical alignment review

**Agreed registration for visualisation, 29 December 2026** — The [3D study](model.md) uses the British National Grid placement from EX-0000 R2-02 and the original campus origin. The horizontal adjustment is zero. The main site and substation platforms sit at 42.50 and 45.00 m AOD respectively. The red line remains approximate. This records the choice for the study and carries no planning or survey approval.

Read the four-page PDF or open TVPDC-alignment.html from the private build. The HTML lets you switch the indicative layout, hide demolition outlines and compare Buildings 1–4 against the surface data. **Test site shift** moves a diagnostic outline only. It never writes a correction into the map or model.

## Evidence

- The existing [map and evidence register](../review/DATA.md) use British National Grid metres relative to E 474700 and N 174200 with vertical zero at 42 m ODN. The original construction polygons differ from the exported and rounded map rings by less than 1 cm. This checks the file conversion only.
- Match the existing site block plan EX-0001 to the same fourteen-line grid as DM-0000, PP-0001 through PP-0003 and IP-0001/0002. Use ten reference segments and test 150 withheld segments on each sheet. The 0.049 m largest residual describes the internal alignment of related drawings. The red line comes from an approximate Land Registry image. The architectural notes warn against measuring dimensions from printed scale.
- Compare DM-0000 and EX-0001 centre positions for all three demolished offices. In the retained area the main body of Building 4 is complete on EX-0001. Exclude the attached auxiliary fills and clipped part of Building 5. The centre comparison uses area-weighted polygon centroids. Test the effect of translating every drawing by the vector needed to match Building 3. The offset gets worse at every other office checked.
- The revised tree report, PDF p. 85, includes a background titled TOPO TVDC. Fit each axis to repeated labels at 50 m intervals, using 26 of 27 eastings and 20 of 20 northings after excluding labels displaced over one PDF point from the initial fit. Test common background strokes longer than 5 m on EX-0001, allowing reversed direction. Require both ends to match within 1.1 m, both displacement vectors to agree within 0.10 m and each segment to be used once. The 285 accepted correspondences cover all four quadrants. The median shift of about half a metre could reflect label placement. The two drawings may share base data. This test supplies no new survey control.
- Check both access arrow centres from PP-0003 against the fixed campus road axis (OSM way 424202597) and the main and service drive edges in each illustration. Match the new approaches to the road edge in the model. Use the highway drawings for detailed design. The plotted arrows are approximate.
- Check roof edges against the [Environment Agency 1 m last-return DSM](https://environment.data.gov.uk/spatialdata/lidar-composite-digital-surface-model-last-return-dsm-1m/wcs?request=GetCapabilities&service=WCS&version=2.0.1) sampled over a 520 × 500 m rectangle. Subtract the fixed 1 m terrain snapshot, interpolated to pixel centres. The diagrams show height bands at 3, 7, 11, 15 and 19 m above existing ground. Profiles across the middle 70% of Building 3’s long edges test the nearest drop through 9 m and repeat with thresholds of 7 and 11 m. The apparent offsets are approximate. The point spacing, acquisition dates, overhangs and cladding conventions limit interpretation. The original campus already used composite LiDAR, so the comparison shares evidence with the model.
- Sample the smoothed campus terrain at 1 m grid nodes under the two platform polygons. Report the 10th to 90th percentiles and the nine existing edge-label comparisons. Labels have no precise survey marks. Platform levels take precedence over the existing terrain within each platform. PP-0300 shows typical sections. Use the explicit [level and height schedule](../review/data/heights.csv) for values. Both the lodge and pressure reducing station remain unresolved vertically.

## Floor and roof drawings

The separate two-page **TVPDC-floor-review.pdf** shows how the floor and roof drawings relate to the overall height plan. In **TVPDC-floor-review.html** switch between the three floor levels on the second page. The lake is towards the top of these diagrams. All eight sheets are R2-03. The [saved comparisons](floors.json) use local east and north metres and retain the source digests, URLs, registration residuals and selected plan fills.

- PP-0100 through PP-0103 use the same ten controls and 150 checks as the other parameter plans. IP-0100 through IP-0103 rotate the site and subdivide part of the boundary differently. Use ten corresponding, non-repeated segments and withhold 138 more on each sheet. Fit a uniform scale, rotation and translation. The largest residual on the eight sheets is 0.044 m. This checks drawing alignment only.
- IP-0100 through IP-0102 identify four hall rooms on each storey. Check both the word “Hall” and the adjacent number inside each filled room, then store the room centroid for labelling. The floor plans refer to a 33 kV substation. Keep individual room fills, internal voids and the outer façade separate. The entrance, set-back ground floor, projections and upper screen can be cross-checked against the Design and Access Statement, part 2, pp. 9–16. The [visual references](../review/data/visual-references.csv) inform appearance only.
- Compare the chiller fills on IP-0103 and PP-0103 with the +30.5 m hall area and the +22.5 m electrical area on PP-0002. About 12% of the illustrative chiller fill lies over the lower area, while the parameter roof follows the hall zone closely. This ratio compares areas on the drawings and cannot establish equipment heights, finished dimensions or a compliance issue. The study keeps the disputed strip at the lower roof level and includes rooftop plant within 30.5 m.

With the private archive available, run `proposal/.venv/bin/python proposal/tools/floor_review.py --check`. Omit the flag to regenerate the comparison after reviewing changed sources. Use `proposal/.venv/bin/python proposal/tools/floor_report.py` to build and test the offline HTML and PDF from the saved comparison, without the archive.

## Existing site contents

The [placement check](context.csv) compares the working Before scene with the registered plans. The [original placement counts](context-original.csv) record the inherited model before checking planting against the road mesh. The working file omits 41 nearby canopy points, 67 hedge points, 28 reed points and 263 distant planting points that intersected paving. These are modelling corrections. The historical Blender file and the planning evidence remain unchanged.

- The existing scene has 241 parked cars. The application boundary intersects 110 of their plan outlines. The other 131 are outside. Both barrier pivots are inside the boundary and outside the two stated platforms. Keep the stationary entrance arms in the existing view only.
- For each illustrative option, 38 car outlines intersect a proposed building or plant footprint. Testing centres alone would find 32 for 33 kV and 31 for 132 kV. The outline check projects each existing car mesh after scale, rotation and translation, then uses its convex hull including mirrors. It is deliberately conservative. Several columns can count the same object.
- Only five existing car outlines intersect the drawn bays in each illustration. Use the 72 planned bays as the starting point for replacement parking. The number of cars to show in use would be an artistic choice.
- Lights, benches and planting use insertion points. A canopy point represents one model instance. It cannot establish the number or status of surveyed trees. Check crowns, paths, roads, ground, shadows and occlusion around the application line separately. Use the tree report for retention decisions.

Run `proposal/.venv/bin/python proposal/tools/context_audit.py --check` from the repository root after [extracting the existing Blender model](../../ThamesValleyPark/Construction/README.md#export-to-the-web). Omit `--check` to regenerate the CSV from that extraction. Keep this baseline separate from any proposed scene.

## Reproduction

From the repository root, with the dependencies in the [proposal guide](../README.md), the private source archive and GDAL command-line tools available, run the following to regenerate the analysis.

    proposal/.venv/bin/python proposal/tools/registration.py --fetch

The optional download is stored under the ignored work folder and checked against its SHA-256 digest. Subsequent builds can omit the flag. The derived [registration file](registration.json) stores the source URL, digest, diagram cells, measured offsets, terrain checks, matched line centres and a digest of the saved map. Each match is local east, north, east difference and north difference in metres. The diagnostic translation is used only for comparison.

Build and test the private HTML and PDF offline from saved data with these commands.

    proposal/.venv/bin/python proposal/tools/alignment_report.py
    proposal/.venv/bin/python proposal/tools/check_alignment.py

The default output is in proposal/.work/dist. Firefox and WebKit checks accept the same engine options as the map checks. The archive is excluded from both deliverables.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Contains Environment Agency information © Environment Agency and/or database right under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Manrope is licensed under the [SIL Open Font License](../review/fonts/OFL.txt). Original plan and report rights remain with their publishers.

## Exterior lighting

The [registered lights](lighting.json) use [Appendix B of the revised strategy](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=8DEAC490731D43AF966CB4E8F575B312#page=22). The [extraction script](../tools/lighting.py) accounts for the 270° page rotation, fits three building extents to IP-0002 and checks the fourth independently. The largest residual on the hall extents is 0.049 m. This describes consistency between drawings only. The 59 on-site symbols exclude the example in the drawing key. The [model notes](model.md#planting-drainage-and-lighting) explain clearances, the alternative layout and the difference from the written schedule.

With the archived PDF available, run `proposal/.venv/bin/python proposal/tools/lighting.py --check` from the repository root. Omit the flag to regenerate the registration from the saved overlay and source PDF.
