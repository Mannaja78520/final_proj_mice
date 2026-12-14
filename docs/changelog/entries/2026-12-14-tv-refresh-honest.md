---
date: 2026-12-14
kind: fixed
prs: -
area: tv
title: TV Refresh no longer says "Updated" when the hub or Nong did not answer, and the page reads better with a screen reader
---
Problem: Refresh always ended with "Updated <time>", even with the hub down, because the show list and the status check swallowed their errors. The now-playing line, a live region, was rewritten on every poll (600 ms while playing), so screen readers repeated it; the progress bar, the chosen mode and the speech box had no accessible name or state, and the Mute button was a small tap target.
Method: loadSequences and poll now report whether they got an answer, and Refresh says "Updated" only when both did; otherwise it says the hub did not answer, Nong did not answer, or it is still checking. The now-playing line is written only when its words change; the progress bar has role=progressbar with its value, mode buttons carry aria-pressed, the speech box has a label, joint bars are hidden from screen readers (their values are text) and Mute is at least 32 px tall. check_press_feedback runs the TV script under node for the four Refresh cases.
By: 2026-12-14 12:20 claude - TV Refresh no longer says "Updated" when the hub or Nong did not answer, and the page reads better with a screen reader
