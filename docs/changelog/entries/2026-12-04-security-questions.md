---
date: 2026-12-04
kind: new
prs: -
area: hub
title: Forgot password: optional security questions
---
Problem: a customer who lost both the password and the recovery code had to use the reset file on the hub PC.
Method: optional security questions (config/security_questions.json); answers kept as salted hashes on the PC; shared lockout.
