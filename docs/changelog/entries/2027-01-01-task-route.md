---
date: 2027-01-01
kind: new
prs: -
area: tools
title: A request gets its task type: files, skills, steps and reminders
---
Problem: the AI had to guess which files and skills a request needs, and web work skipped required skills until QC failed at the end.
Method: config/task_types.json maps words (Thai and English) to subsystem headers, skills, steps and reminders; tools/task_route.py hands that to Claude and Codex (UserPromptSubmit), Gemini (PreInvocation) and AI Watch workers. It only advises.
Numbers: SKILL.md text of the five web skills QC demands is about 46.5 kB (roughly 11.6k tokens, estimated as bytes/4); a brief is under 1 kB per request.
Late plan: the task file was filled in after the first code commit, during one short sitting.
By: 2027-01-01 00:38 claude - A request gets its task type: files, skills, steps and reminders
