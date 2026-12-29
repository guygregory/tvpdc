# Archived campus film

This directory preserves the source campus footage and production notes for reference. The MP4 files predate this study. They include historic signage and vehicle movement and are excluded from the website.

Both [the proposal](../Construction/study_views.py) and [the existing campus](../Construction/visit.py) use six real-time camera moves over 45 seconds. The former uses *Thames Valley Blueprint* and the latter keeps *Synergy in Motion*. The [original timing sheet](Thames-Valley-Park-Scene-Times.csv) covers nine shots in a different edit. The [horizon notes](Horizon/README.md) describe the extended background data used in the archive film. The web model retains its own 6 × 4 km landscape.

## Film editions

v1.4.0 doubles the frame rate to 48 fps. Each original ProRes frame from v1.3.0 occupies an odd-numbered frame in the new master. Each even-numbered frame is a separate render from the same camera, 1/48 of a second later. The Building 1 entrance shot uses the 48 fps preview. The cut times, playback speed and continuous soundtrack are unchanged.

The archived Blender project still uses 24 fps. For example, shot 2 spans Blender frames 121–240 and film frames 241–480. The 48 fps render retains the 1/64-second exposure, the Building 4 railing treatment and the Reading skyline.

v1.3.0 removes flashes from the steel railings on Building 4 in shot 2 (00:05.000–00:10.000). All 120 frames were rendered again using the original camera path and [Reading skyline](Horizon/README.md). The other eight shots and the full soundtrack carry over from v1.2.0.

To inspect the finish in Blender 4.5, open an archival copy of the source model and run [rail_finish.py](rail_finish.py) in the Scripting workspace. It sets the Blender render range to frames 121–240 and applies a brushed finish to the railings in memory. The film uses eight samples per pixel across the full frame and a separate pass over Building 4 at twice the linear resolution with 24 samples per pixel. The web viewer and packed model are unchanged.

v1.2.0 replaces the repeating dark line on the roads with fine asphalt grain. Shots 1, 3, 5 and 7 were rendered again. Both formats reuse shots 2, 4, 6, 8 and 9 and the full soundtrack from v1.1.0. The camera moves and cut times are unchanged.

In v1.1.0, the grass around the entrance sign is green in the opening shot and across the lake in shot 8. Shots 2, 8 and 9 show the [surrounding landscape](Horizon/README.md) with local terrain, rooftops and tree lines. Both formats retain the original video from 10.000 to 35.000 seconds and all 45 seconds of audio without re-encoding.

The original edition shows the dry summer lawn and the earlier skyline. The smaller 768 × 432 MP4 is a timing preview made with the earlier web geometry. It follows the same nine shots and cut times.

See the [project credits and sources](../../README.md#sources-and-scope).
