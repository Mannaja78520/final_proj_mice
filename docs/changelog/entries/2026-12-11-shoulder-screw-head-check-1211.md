---
date: 2026-12-11
kind: improved
prs: -
area: docs
title: Record shoulder screw CAD clearance and check head/hand direction
---
Problem: Shoulder hex screw clearance and head/hand orientation in the SolidWorks assembly were unrecorded.
Method: Inspected SolidWorks assembly read-only via COM (face tessellation + mate entities) and logged CAD measurements to docs/experiments/experiment-records.md.
Numbers: M3x25 clear >= 180 mm (shim 3x4x0.5 suggested); 4 of 6 tilted M3x16 fail straight insertion (12.5-17.8 mm vs ~16 mm needed); see docs/experiments/experiment-records.md.
By: 2026-12-11 21:25 gemini - Record shoulder screw CAD clearance and check head/hand direction
