"""Keep the two photographic surveys distinct, including caption conflicts."""

import re

import pymupdf as pdf
from drawings import CATALOGUE, ORIGIN, verified

# VP, short location name, OS easting/northing, printed direction, time,
# approximate altitude AOD (spring only). PDF page is the position in each list.
SPRING = [
    (1, "Park picnic area", 474723, 174318, "South", "12:43", 35),
    (2, "Thames Path · EARL3", 474285, 174607, "Southeast", "13:30", 33),
    (3, "Thames Path · west", 473638, 174024, "East", "13:12", 36),
    (4, "Inglewood House · Sonning Lane", 475492, 174958, "Southwest", "14:38", 60),
    (5, "London Road railway bridge", 475284, 174121, "West", "10:50", 72),
    (6, "Bulmershe Park", 474834, 173038, "North", "11:16", 63),
    (7, "West of Milestone Wood", 474104, 176843, "South", "15:57", 77),
    (8, "Thames Path · east", 476355, 176810, "Southwest", "15:12", 35),
    (9, "Foxhill Lane", 473334, 176958, "South", "16:31", 76),
    (10, "Hilltop Road and London Road", 474877, 173806, "North", "11:40", 64),
]
SUMMER = [
    (1, "Park picnic area", 474722, 174314, "South", "08:06", None),
    (2, "Thames Path · EARL3", 474275, 174607, "South East", "08:46", None),
    (10, "Hilltop Road and London Road", 474872, 173802, "North", "09:38", None),
    (11, "Shepherds Avenue and London Road", 474856, 173833, "North", "09:15", None),
]


def photos(sources):
    for season, key, records in [("Spring", "SPRING", SPRING), ("Summer", "SUMMER", SUMMER)]:
        url = sources[key]["url"]
        (source,) = (row for row in CATALOGUE if row["url"] == url)
        summer = season == "Summer"
        with pdf.open(verified(source)) as doc:
            assert len(doc) == len(records)
            for page, (n, name, e, north, direction, time, altitude) in enumerate(records, 1):
                raw = doc[page - 1].get_text()
                text = re.sub(r"\s+", "", raw.lower())
                camera = "Canon 5DSR" if summer else "Canon EOS R6"
                kind = (4 if n in (1, 2) else 2) if summer else 1
                for check in [
                    str(e),
                    str(north),
                    time,
                    direction,
                    camera,
                    "type" + str(kind),
                    "90",
                    "cylindrical",
                    "50mm",
                    "1.6m" if summer else "1.70m",
                    "25.08.2026" if summer else "14/APR/2026",
                ]:
                    assert check.lower().replace(" ", "") in text, (key, page, check)
                if altitude is not None:
                    assert f"approximately{altitude}maod" in text
                x, y = int(e - ORIGIN[0]), int(north - ORIGIN[1])
                note = ""
                if not summer:
                    note = "Council lists Figure 8 part 1. Printed sheet says Figure 9."
                if summer and n == 11:
                    assert "vp10:" in text and "vp11:" in text
                    note = (
                        "Heading says VP10. Image labels, location and appraisal pp. 6 and 15 "
                        "identify VP11. Retain this discrepancy for review."
                    )
                yield {
                    "viewpoint": n,
                    "location": name,
                    "season": season,
                    "date": "2026-08-25" if summer else "2026-04-14",
                    "time": time,
                    "easting_m": e,
                    "northing_m": north,
                    "local_x_m": x,
                    "local_y_m": y,
                    "within_context": -4700 <= x <= 1300 and -1300 <= y <= 2700,
                    "direction": direction,
                    "projection": "Cylindrical",
                    "horizontal_fov_deg": 90,
                    "camera": camera,
                    "lens_mm": 50,
                    "lens_height_agl_m": 1.6 if summer else 1.7,
                    "approx_altitude_m_AOD": altitude,
                    "visualisation_type": kind,
                    "source": key,
                    "pdf_page": page,
                    "url": url + "#page=" + str(page),
                    "note": note,
                }
