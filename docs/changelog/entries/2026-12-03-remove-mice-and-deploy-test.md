---
date: 2026-12-03
kind: new
prs: -
area: install
title: Remove MICE with one command, and test an install on a brand-new Windows when you ask for it
---
Problem: (optional, notable items only) what was wrong, one line.
Method: (optional) how we solved it, one line.
Numbers: (optional) measured before/after; link docs/experiments/.
---
Problem: removing MICE left pieces on the PC (models, keys, a changed sleep setting, programs), and the first remove script could have stopped another MICE or deleted a developer's copy of the code. Testing an install needed a spare PC.
Method: the installer now writes down each thing it makes, outside its own folder. The remove command takes away exactly those, finds everything else that points into the folder (running programs, auto-start, shortcuts, firewall, PATH), saves your own work to Documents first, then looks again and names what is left. A separate test installs MICE on a clean Windows in a virtual PC, checks it, removes it and compares the whole PC with before. It only runs when somebody asks for it (docs/deploy_test.md).
