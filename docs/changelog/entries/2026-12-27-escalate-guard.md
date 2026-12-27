---
date: 2026-12-27
kind: improved
prs: -
area: ai
title: Two failed fixes now force a stronger AI before the work can land
---
Problem: The rule "after a failed fix use more effort or a stronger AI" existed since 2026-12-21, but only work started by AI Watch followed it. A chat could try the same way again and again, and nothing counted.
Method: tools/escalate.py writes each failed try into the task file (by hand, from red QC on new code, and from AI Watch), raises the Tier for the next start, and gives the work to a stronger or other AI first. After two failed tries QC and `handoff.py done` stay red until such an AI answered.
Numbers: 66 of the 91 fixes logged since 2026-12-15 have another fix in the same area within 2 days, so a fix now says `Fixed before: no` or names the earlier pull requests.
By: 2026-12-27 13:49 claude - Two failed fixes now force a stronger AI before the work can land
