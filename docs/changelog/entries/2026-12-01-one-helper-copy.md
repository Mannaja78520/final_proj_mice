---
date: 2026-12-01
kind: improved
prs: 295
area: code
title: Helpers that were written again inside one app now exist once, and QC stops new copies
---
Problem: the user asked if the same small helper written again and again inside one app wastes code and AI tokens.
Method: measured every app (jscpd + a function-by-function pass); merged the same-app copies into one shared helper each (Voice page list options, QC test helpers, a second copy of the thesis builder, gacha/USB probe helpers); new QC check `check_one_helper_copy` fails a new same-app copy. Copies between different apps stay on purpose (each app runs alone).
Numbers: 179k lines of live code, copy-paste under 1.2% in every app except tools (6.7%, the thesis builder copy); 46 files, about 2,235 lines removed and 361 added; no runtime speed or memory change worth measuring (the Voice page is 1.4 KB smaller).
