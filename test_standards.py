import json
import pathlib

import standards


def rule(cfg, name, kind):
    ruleset = next(r for r in standards.rulesets(cfg) if r["name"] == name)
    return next((r for r in ruleset["rules"] if r["type"] == kind), None)


def test_nobody_bypasses_the_protection_of_main():
    # Force pushes, unsigned commits and red checks must stop the owner too.
    assert standards.rulesets({})[0]["bypass_actors"] == []


def test_a_repository_without_ci_requires_no_check():
    # A required check that never reports would block every pull request for good.
    assert rule({"check": None}, "main (no bypass)", "required_status_checks") is None
    assert rule({}, "main (no bypass)", "required_status_checks")


def test_squash_only_where_the_auto_port_needs_it():
    name = "main: pull request (admin push bypass)"
    assert rule({}, name, "pull_request")["parameters"]["allowed_merge_methods"] == ["rebase"]
    assert "squash" in rule({"squash": True}, name, "pull_request")["parameters"]["allowed_merge_methods"]


def test_covers_ignores_added_fields_but_not_weaker_rules():
    want = standards.rulesets({})[0]
    have = json.loads(json.dumps(want)) | {"id": 1}
    assert standards.covers(want, have)
    have["rules"].pop()
    assert not standards.covers(want, have)


def test_a_bypass_added_by_hand_is_a_difference():
    want = standards.rulesets({})[0]
    assert not standards.covers(want, json.loads(json.dumps(want)) | {"bypass_actors": standards.ADMIN})


def test_every_exception_from_the_rules_says_why():
    repos = json.loads((pathlib.Path(__file__).parent / "repos.json").read_text())
    assert [r for r, c in repos.items() if c.get("rules") is False and not c.get("why")] == []
