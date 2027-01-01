---
date: 2026-12-27
kind: improved
prs: -
area: camera
title: Found where the grey bars in the PC camera picture start
---
Problem: grey bars pass through the PC camera picture at times; it was not known where they start.
Method: read the raw camera stream before Windows decodes it. Pieces of the picture are already missing there. On 2026-12-31 a record of every USB packet showed why: packets fail in a regular beat of about 2 ms, and a picture breaks when about 1 ms in a row is lost. On 2027-01-01 Ubuntu showed the same bars, and the USB controller itself reported that it could not take the camera data in time. So the computer side is the likely place, and the Windows driver is not needed for the fault. On 2027-01-02 the bars could be made on demand by reading both disks hard, and full fan speed (MSI Center, Cooler Boost) removed them: 0 bad of 29,749 pictures in 28 minutes under the same load. So too little cooling inside the PC brings the bars. Which part gets too hot is not known yet; the app still paints the bars over.
Numbers: docs/experiments/experiment-records.md, sections 2026-12-27, 2026-12-31 and 2027-01-02 Grey bars.
By: 2026-12-27 13:44 claude - Found where the grey bars in the PC camera picture start
