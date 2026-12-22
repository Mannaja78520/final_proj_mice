---
date: 2026-12-14
kind: improved
prs: -
area: tools
title: A review task goes to an AI from another company than the one that wrote the work
---
Problem: a review task could go back to the same company's AI that wrote the work (for example Claude reviewing Claude), so the review was not independent.
Method: a reviewer task names who wrote the work in a new `Written-by:` line; AI Watch then skips AIs of that company, and when none other is free the review waits (never counts as passed) and says the brief can go to Claude Duet by hand.
By: 2026-12-14 12:28 claude - A review task goes to an AI from another company than the one that wrote the work
