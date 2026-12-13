# Scan-band preparation — geometric draft

The preparation panel constructs main-cylinder OD entry poses targeting sample
points between corresponding root/cap training meshes. Direct and reflected
central rays use exact line/cylinder intersections and specular reflections;
the inverse construction is checked against flat-wall skip limits and cylinder
reflection laws. Both local cross-profile directions and 45/60/70° are sampled.

This is not a continuous coverage proof. Contact/access uses a rectangular
footprint (assumed dimensions are explicit), declared excluded rectangles,
pipe ends and a sampled opening/weld clearance guard. Finite beam width,
validated overlap, branch-pipe firing and general double-skip RF are missing.

The existing demo has MF1 outside the represented weld proxy. Other catalogue
entries are unlocated. At the current 384 target-centre sampling, 382 have a
constructed geometric path. Two lie slightly above the homogeneous pipe OD.
Only 92 target centres have a path passing the current bounds/access checks.
These are counts of sample points, never a percentage of proven weld coverage.
The current narrow operator bounds are retained; they are not widened silently.

A source-case snapshot, fingerprint, algorithm revision and explicit false
complete-coverage flag are preserved in JSON. The RF report includes the draft
summary and chosen view. Changed preparation inputs mark the draft stale.
The workflow does not modify recorded RF, calibration or the user's scan points.

Verification: tools/check_scan_band_geometry.py and
 tools/check_scan_band_browser.py (local Streamlit). Python dependencies are
already present in the production app. Acoustics source files are unchanged.

Public Streamlit verification after b68d5c3: calculation, access-gap flags,
out-of-volume flaw warning, unchanged recorded RF, JSON export, inclusion in
HTML report, language persistence, source-case staleness and subsequent live
RF calculation passed in a fresh browser session. Tests wait for the hosted
component frame to settle after loading the case.
