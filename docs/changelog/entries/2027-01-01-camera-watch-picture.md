---
date: 2027-01-01
kind: fixed
prs: -
area: camera
title: Camera: no broken picture in the single-camera window, Thai guide uses Thai button names
---
Problem: the single-camera window showed a broken picture icon, and the Thai guide named buttons in English.
Method: hide the picture when there is no stream, add a link back, use the Thai button names.
Fixed before: no
UI impact: unchanged - same wording and controls; the camera window only hides the broken picture and its existing message links back.
By: 2027-01-01 18:57 claude - Camera: no broken picture in the single-camera window, Thai guide uses Thai button names

The single-camera window no longer shows a broken picture when no camera is chosen or the camera does not answer, and it links back to the Cameras page. The Thai camera guide now uses the same button names as the Thai page.

Web skills: webapp-design, impeccable, agent-browser, break-ui, fix-layout-shift
Web proof: /app/camera/watch.html, 390 and 1280 px, console errors 0, layout shift 0 (stream, missing camera, no camera; slow stub hub), long name, no sideways scroll
