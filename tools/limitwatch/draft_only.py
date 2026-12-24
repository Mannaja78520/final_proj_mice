"""Work only a person may merge (user 2026-12-24): a problem report sent to an AI ends as a DRAFT pull request.

Its task and branch are named draft-report-...; auto-merge.yml and AI Watch both read that name, so neither
depends on the worker AI following its instructions. Split children keep the prefix (claude/<parent>-<slug>).
"""
PREFIX = "draft-report-"


def is_draft_only(branch):
    return str(branch or "").split("/", 1)[-1].startswith(PREFIX)
