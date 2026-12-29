# Thames Valley Park Data Centre · proposal evidence

Phase 1 collects sources for an independent visualisation. This snapshot covers [Wokingham application 262274](https://planning.wokingham.gov.uk/FastWebPL/detail.asp?AltRef=262274) and the [project consultation website](https://www.tvpdc.co.uk/) on **28 December 2026**. Check for amendments and decisions before using it for a new assessment.

## Geographical review

The [agreed alignment and reproducible checks](alignment/README.md) cover existing offices, retained context, access points, roof edges, the topographic base and the vertical datum. The review includes a four-page PDF and an interactive test of the effect of moving the drawings to fit Building 3. The [model notes](alignment/model.md) identify the source and interpretation of each part of the 3D study.

The [floor and roof review](alignment/README.md#floor-and-roof-drawings) compares the eight floor and roof sheets with the site height plan. The [existing site check](alignment/README.md#existing-site-contents) records where parked cars and landscaping intersect the illustrative options. The [exterior lighting check](alignment/README.md#exterior-lighting) registers the revised strategy to the 132 kV plan. These checks leave the model unchanged.

## Review the overlay

Use **Compare** in the [3D viewer](../README.md) to switch scenes. Open **Map** to inspect the corresponding plans, select a feature and visit its location in 3D. This folder holds the [eight-page review PDF](review/TVPDC-review.pdf) and [standalone map](review/index.html). To run the standalone review, use this command from the repository root and open [the local map](http://127.0.0.1:3001/).

    python -m http.server 3001 --bind 127.0.0.1 --directory proposal/review

The portable export includes a standalone HTML file that also works from disk in a current browser. Only publisher links need network access.

- **Illustrative** opens on the 33 kV example. Switch to 132 kV to compare the compound, service drive and planting. The [18 December response, §1.5](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=23E827C448134BA6AE74E4F2E8B2C432#page=2) reports an expected preference for 132 kV. The initial view is a display choice, and a final selection remains unconfirmed.
- **Parameters** shows the submitted development areas, fixed frontage and heights above proposed grade. Turn on **Ground levels** for the proposed platforms and the existing edge labels. Select a feature to see its basis and source pages.
- **Existing** opens with the demolition outlines over the current campus footprints. Check Buildings 1–3, their links and the two access points. The drawing centre of Building 3 sits about 2 m from the corresponding model centre.
- **Summer viewpoints** locates the four August comparison photographs. The [viewpoint table](review/data/viewpoints.csv) keeps the ten April panoramas separate. **Tree changes** locates the four additional individual removals described for the larger substation. Keep the tree report’s earlier drawing revision in mind.

The [data notes and open issues](review/DATA.md) explain the grid, the limits of registration and how to read the [feature register](review/data/features.csv) and [GIS overlay](review/data/site.geojson). Use [height calculations](review/data/heights.csv) for stated and derived vertical values. The [visual reference register](review/data/visual-references.csv) links the two rendered façade concepts to the architectural design studies. Architectural plans take priority for siting, dimensions, levels and heights. Rendered views inform appearance only.

The [Blender file](../ThamesValleyPark/TVPDC.blend) and viewer use the accepted grid placement and proposed platform levels. They keep the illustrative layouts, submitted height envelopes and existing campus separate. The earlier alignment and floor reports document the comparison that informed this decision. Offline video production and publication remain outside this stage.

## Build and test

With Python 3.12 and Chromium installed, run these commands from the repository root. Set the CHROMIUM environment variable if the binary is outside the search path.

    python3.12 -m venv proposal/.venv
    proposal/.venv/bin/python -m pip install -r proposal/requirements.txt
    proposal/.venv/bin/python proposal/tools/build.py
    proposal/.venv/bin/python proposal/tools/check.py --out proposal/.work/dist
    proposal/.venv/bin/python proposal/tools/viewer.py --check
    proposal/.venv/bin/python proposal/tools/alignment_report.py
    proposal/.venv/bin/python proposal/tools/check_alignment.py

The ordinary build reads the saved overlay and compressed context. It generates the review PDF, then writes a portable map, PDF copy and review ZIP into the ignored build directory. Pass --out with another private directory to change that destination. Keep all research outputs outside docs. The standalone HTML embeds its data, typeface, licence and PDF. The review ZIP includes no source PDFs, copied website images or public submissions.

After editing map sources, run `proposal/.venv/bin/python proposal/tools/viewer.py` to refresh [docs/map](../docs/map/). The exporter allows only the map interface, licensed font, plotted data, simplified context and camera lookup. Keep the archive, source registers, public submissions, research PDFs and copied images private. Use `--check` to detect extra or stale files.

Pass `--rebuild-data` to build.py only when reproducing the registered snapshot from the archived originals. The compiler reads fixed campus footprints from [the baseline](alignment/baseline.json) at revision 0140731. It instantiates the existing ground plan in memory and uses the fixed geographic inputs. The comparison stays independent of later 3D exports. Use the same pinned PDF parser, check file digests and inspect any changes to drawing indexes, colours, versions, pages or control points before adopting a newer source pack.

The checks validate the projected geometry, feature and source IDs, level arithmetic, document pages, archive exclusions and browser interactions. Use --data-only to skip browser checks or --engine firefox and --engine webkit for additional Playwright installations. The server tests use a temporary loopback port. The standalone checks deny external requests and verify that the downloaded PDF matches the generated file.

## Find an original

Browse the [Excel register](TVPDC-catalogue.xlsx) for a filterable snapshot with publisher links. For the machine-readable index, open [catalogue.csv](catalogue.csv) and filter by `role` or search by drawing number. Follow `url` for the publisher's copy or open `file` relative to this folder for the archived copy. The [separate comments register](comments.csv) uses council identifiers and dates to avoid repeating residents' names or submission text.

| Source | Coverage | How to use it |
| --- | --- | --- |
| [Council documents](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/SearchResult/RunThirdPartySearch?FileSystemid=PL&FOLDER1_REF=262274) | 19 plans, 46 statements and reports, 2 forms, 223 comments | Check the application record, revisions and drawing notes. Comments identify concerns for investigation. |
| [Consultation documents](https://www.tvpdc.co.uk/documents) | [Event boards](https://www.tvpdc.co.uk/s/TVPDC-Boards.pdf) and [brochure](https://www.tvpdc.co.uk/s/TVPDC-Brochure.pdf) | Earlier public consultation material. Attribute any claims or illustrations to the project team. |
| [Project website](https://www.tvpdc.co.uk/) | Six pages, sitemap and 18 image URLs | The home and proposals pages show different façade treatments. Keep these alternatives separate. |

The 319 files include the council application page and document index. The Excel drawing sheet groups 20 records because the council filed identical copies of PP-0001 under plans and reports. Three separate website URLs also serve the same axonometric image. The scope covers the published records, website pages and their content images. It excludes site infrastructure such as scripts, fonts, tracking resources and resized image variants.

## Read the drawings in order

The council describes an **outline application with all matters reserved except access**. Use the parameter drawings to assess the submitted limits. Treat illustrative drawings and consultation images as examples of possible designs.

| Question | Start with | What to check |
| --- | --- | --- |
| What changes? | [Existing block plan EX-0001](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB021) and [demolition DM-0000](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB01F) | Identify each retained or removed structure. |
| Where can development occur? | [Development zone PP-0003](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB02B) and PP-0100 through PP-0103 | Separate red line, development limits, exclusion zones and footprints. The plans flag an approximate boundary and caution against scaling. |
| How high is each element? | [Levels PP-0001](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=7927DFD5D62C4FDD9E89F6952AADE7CC), [heights PP-0002](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB02A) and [sections PP-0300](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB030) | Heights are measured above proposed ground. Confirm the applicable ground datum for each zone before converting to local Z. |
| Which layouts are alternatives? | [Illustrative site IP-0000](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB023), IP-0001 and IP-0002 | Review the 33 kV and 132 kV substation layouts separately. |
| What can residents see? | [Viewpoint map](https://publicaccess.wokingham.gov.uk/PublicAccess_LIVE/Document/ViewDocument?id=6BA284F4A69D4FCB8E2CC5D3EF7AB056), LVIA Figure 8 parts 1 and 2, revised tree and lighting reports | Match camera positions, fields of view and seasonal screening. Keep cinematic planting out of evidence views. |

For each further measurement, record the drawing ID, revision, page, units, datum and uncertainty. Mark dimensions as stated, derived or assumed. Review the 2D overlay and unresolved questions before changing the 3D scene.

## Archive handling

- `category` preserves council filing categories. `role` is a working classification. `received` is the council receipt date. `status` reflects wording in a document title. A blank status gives no assurance that a document is current.
- Keep both revised and superseded issues. Use the revised lighting and arboricultural reports first. Keep repeated records for provenance even when their SHA-256 digests match. Prefer redacted copies when reviewing the design and access statement.
- The originals in `archive/` are private research copies, ignored by Git and outside the site in `docs/`. They may contain personal information and third-party material. Keep them out of public builds and review rights before reuse. Website HTML is a source snapshot that may still request remote resources.
- With Python 3.11 or newer, run `python proposal/archive.py` from the repository root to verify sizes and SHA-256 digests offline. To restore missing copies use `python proposal/archive.py --fetch`. Add `--include-comments` to include public submissions and the original council index. Downloads must match the recorded hashes. Dynamic pages may change and require a new, separately dated snapshot.
- For updates, compare council IDs and the website sitemap against the registers. Preserve old versions and add retrieval dates for new material. Never silently replace a changed source under an old hash.

See the [Phase 5 identity review](phase-5.md) for the presentation requirements.
