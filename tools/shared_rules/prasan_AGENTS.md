# Rules for AI helpers in Prasan

1. Read `README.md` first, then only the file or section you need.
2. Tests: `python -m unittest discover tests`. Say what was not tested.
3. Never commit or show keys, passwords, sign-in files, real chats, names or face pictures. Pictures for a review use test data from `tests/demo_app.py`.
4. Tests that delete, move or change data use a temporary folder and their own free port. Never touch a running Prasan's data.
5. Stop only the programs you started.
6. Shared skills (`.agents/skills/`, list in its `README.md`): bundled in git so every PC and AI (Claude, Codex, Gemini) uses the same skills. Read the matching `SKILL.md` yourself, without being asked:
   - Before making or changing a web page: `webapp-design` and `impeccable` (and `frontend-design` for a new look)
   - After changing a web page: open the real page and look at it at phone and desktop width with test data, then go through `agent-browser`, `break-ui` and `fix-layout-shift`. Say which of these you ran.
   - Animation: `animate` before, `review-animations` after (`animation-performance` when it is not smooth)
   - Communication & token thrift: `caveman`, `plain-speak`, `token-thrift`
   - If a skill or a tool it needs is missing, say so. Never claim a skill was used when it was not.
7. Work on a branch and open a pull request. Do not push to `main`. Before starting, fetch and check that nobody else is working on the same files.
8. From 4 files or about 150 changed lines, write a short plan first. For 8 files or more, or risky work (login, data, install, update), have a second AI argue against the plan, at most 2 rounds.
9. Before you start each new task from the person, look for what the person did not think of, what is unclear and what is wrong. Say only what is real, with the reason and a better option, unasked and before the step it affects. Nothing found: just start; never make up an objection. If the person is not convinced and the problem is still real, argue again with a new reason until they agree or say to do it. Wait for the answer first only when the step cannot be undone and the person did not order it, or when another rule here says to ask first. The same goes for a problem found later.
10. When you start work, and in each progress report, say what is left, why, and one tight clock time from similar past work (a range of 30 minutes at most); say unknown rather than invent one. Once that time passes and the work is not done, tell the person a new time the same way, with what is still left and why.
11. Root cause: do not name a cause before it is proven. Follow the data through every step from the source to the screen and check each one, compare with a case that works, then switch the suspected cause off and on and see the fault go and come back. Until then call it a guess and say what would prove it; where it cannot be switched, say which evidence stands in for that.
12. Cameras in tests: open only the PC's own camera, by its name. Never open a camera by number, the browser's default camera or a phone camera ("Windows Virtual Camera", Galaxy, iPhone): it wakes the person's phone. Browser tests use a fake camera (`--use-fake-device-for-media-stream`). The product itself still lists phone cameras.
13. Report every finding: write each result down the moment a job, test or trial ends. Before the final report go through all of them and give every finding, also speed, a bad result and what was not run.
14. Gaps every time: each report about an app or a piece of work also says, short, what is still missing, where it is weak or broken, what would make it better and the downside of how it is now. Only real, checked ones; mark a guess as a guess.
