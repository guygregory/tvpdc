"""The six shared lake tour curves for Blender and the browser, in local metres."""

from views import CUTS, PRESETS, shot

# Reuse the inherited landscape passes. Equal durations retain the smooth
# position, speed and focal length at the transition from the lake to overview.
PASSES = (2, 5, 6, 7, 8, 9)
INTERVAL = 45 / len(PASSES)
TOUR = [(i * INTERVAL, (i + 1) * INTERVAL, *CUTS[original - 1][2:]) for i, original in enumerate(PASSES)]
BOOKMARKS = [
    ("Overview", "The existing campus across the lake", shot(TOUR[0], 0)),
    ("Lake", "Fountain and lawn", shot(TOUR[2], 0.5)),
    *PRESETS[2:],
]
