---
date: 2026-12-14
kind: fixed
prs: -
area: hub
title: Fix LabTestCatalog exe DATA layout and add QC check
---
Problem: LabTestCatalog only read DATA/config/lab_tests.d and MiceHub.spec did not bundle tools/lab_noncam.py or tools/lab_tests, so installed exe users saw an empty Lab Test list and could not run noncam tests.
Method: Search both DATA and bundled _ROOTS/asset_root in LabTestCatalog, resolve Python/cwd safely when frozen, bundle lab_noncam.py and lab_tests in MiceHub.spec, and add qc/checks/check_lab_test_api.py.
By: 2026-12-14 13:33 gemini - Fix LabTestCatalog exe DATA layout and add QC check
