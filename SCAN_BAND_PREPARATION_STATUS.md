# Scan-band preparation — geometric draft

The preparation panel constructs main-cylinder OD entry poses targeting sample
points between corresponding root/cap training meshes. Direct and reflected
central rays use exact line/cylinder intersections and specular reflections;
the inverse construction is checked against flat-wall skip limits and cylinder
reflection laws. Both local cross-profile directions and 45/60/70° are sampled.

This is not a continuous coverage proof. Contact/access uses a rectangular
footprint (assumed dimensions are explicit), declared excluded rectangles,
pipe ends and a sampled opening/weld clearance guard. Finite beam width,
validated overlap and branch-pipe firing are missing. The RF engine now offers a
selected three-reflection family (inner/outer/inner on the main cylinder), with
all 16 P/T mode sequences. The total is direct plus that selected family;
intermediate one/two-reflection families are omitted. Plane-image amplitude,
analytic derivatives, independent reverse reciprocity, crack-load coherence
and a full 257-frequency RF were checked. The first complete calculation took
346.54 seconds on this host; this remains a slow validation mode.

The existing demo has MF1 outside the represented weld proxy. Other catalogue
entries are unlocated. The earlier 384-point bilinear sampling was replaced by 576 tetrahedron centres
from the same explicit loft proxy as the volume audit. Each sampled target
belongs to that proxy. All 576 have a geometric path; 148 have a path passing
the original narrow operator bounds/access checks. The new weld-guidance case
uses an explicitly wider preparation window and an implanted flaw in the weld.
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


Operational view: part/root/cap volume, proposed probe footprint and central
path in 3D, with the same selected target in a beam-plane projection. A geometric
scan guide overlays the native surface view and reports current-vs-planned
surface/heading differences. It never silently changes probe angle or RF path
mode; unsupported or mismatching configurations cannot activate the guide.
The original surface mouse interaction remains in place. Recorded points include
plan identity, proposed pose, actual pose and deviations. The new synthetic weld
case has four numerical SDH references; its dominant RF peak lies within their
clock-time domain. Full weld coverage remains explicitly unproven.

Two-surface integration: the same weld/indications remain in the specimen frame.
Main and branch probe poses use explicit rigid frames. Branch visibility uses
finite annuli, the bore opening and the declared weld loft; exact segment
intervals reject void crossings and reflections on buried barrel surfaces.
The same mechanical RF, numerical SDH profile, recording, journal, replay and
JSON/HTML export are reused. The live local browser scenario passed, including
FR/EN restoration. The current case has 514 sampled targets with admissible
branch preparation paths; this is not continuous volume/beam coverage proof.
Junction scattering, a complete wall-return series and instrument qualification
remain outside this radiative research model.
