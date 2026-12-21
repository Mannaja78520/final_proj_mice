"""A task's Role: line picks its tier and adds one short prompt; no Role line changes nothing (user 2026-12-11).

The user asked about the many agent roles of a large library. Loading them all costs context every turn, so five
short roles live in config/ai_roles.json and only the named one reaches that task's fresh session. Pure objects,
no network, no AI is started.
"""
import sys

import qc as F

AREA = "tools"
TITLE = "Task roles: Role: line sets tier and prompt for that task only"
SLOW = False


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    import handoff_fields as HF
    import handoff_lease as L
    from limitwatch.agents import AgentRegistry
    from limitwatch.lease_dispatch import LeaseDispatcher
    from limitwatch.roles import Roles

    roles = Roles()
    t.ok(0 < len(roles.roles) <= 5, "at most five roles", str(sorted(roles.roles)))
    registry = AgentRegistry.load(F.CODE / "config" / "ai_agents.json")
    bad = [n for n, r in roles.roles.items() if r.get("tier") not in registry.tiers or len(r.get("prompt", "")) > 240]
    t.eq(bad, [], "every role has a real tier and a short prompt")

    d = LeaseDispatcher.__new__(LeaseDispatcher)          # only the two methods under test; no state, no git
    d.registry, d.roles = registry, roles
    plain = L.Task("a", "# a\n\nOwner: x\n")
    review = L.Task("b", "# b\n\nRole: reviewer\n")
    forced = L.Task("c", "# c\n\nTier: hard\nRole: explorer\n")
    t.eq(d.task_tier(plain), None, "no valid Role or Tier requires assessment")
    t.eq(d.task_tier(review), "normal", "the role gives the tier")
    t.eq(d.task_tier(forced), "hard", "a Tier line wins over the role")
    base = registry.prompt("status_check", task="b")
    t.eq(d.task_prompt("status_check", plain, task="b"), base, "no Role: prompt unchanged")
    t.contains(d.task_prompt("status_check", review, task="b"), "80% sure", "the role prompt is added")

    head = "# t\n\nOwner: a\nRole: %s\n"
    t.eq(HF.problems(head % "qa-runner"), [], "a known role passes the header check")
    t.ok(HF.problems(head % "chef"), "an unknown role is refused")
