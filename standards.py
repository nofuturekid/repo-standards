#!/usr/bin/env python3
"""Compare the repositories in repos.json with the standard, or apply it.

    ./standards.py check [owner/repo ...]
    ./standards.py apply owner/repo ...

Needs the GitHub CLI, signed in as an admin. `apply` replaces the rulesets that have a name of
the standard and reports every other ruleset; it deletes nothing.
"""
import json
import pathlib
import subprocess
import sys

ACTIONS_APP = 15368  # only GitHub Actions may report the required check
ADMIN = [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}]


def gh(path, method="GET", body=None, ok_missing=False):
    cmd = ["gh", "api", "-X", method, path] + (["--input", "-"] if body is not None else [])
    r = subprocess.run(cmd, input=json.dumps(body) if body is not None else None, text=True, capture_output=True)
    if r.returncode:
        if ok_missing and "HTTP 404" in r.stderr:
            return None
        raise RuntimeError(f"{method} {path}: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout) if r.stdout.strip() else {}


def rulesets(cfg):
    """The three rulesets of the standard for one repository."""
    methods = ["rebase", "squash"] if cfg.get("squash") else ["rebase"]
    fixed = [{"type": t} for t in ("deletion", "non_fast_forward", "required_linear_history", "required_signatures")]
    check = cfg.get("check", "required")
    if check:
        fixed.append({"type": "required_status_checks", "parameters": {
            "do_not_enforce_on_create": False, "strict_required_status_checks_policy": True,
            "required_status_checks": [{"context": check, "integration_id": ACTIONS_APP}]}})
    pull = {"type": "pull_request", "parameters": {
        "allowed_merge_methods": methods, "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": False, "require_code_owner_review": False,
        "require_last_push_approval": False, "required_review_thread_resolution": False}}

    def ruleset(name, target, ref, rules, bypass=()):
        return {"name": name, "target": target, "enforcement": "active", "bypass_actors": list(bypass),
                "conditions": {"ref_name": {"include": [ref], "exclude": []}}, "rules": rules}

    return [
        ruleset("main (no bypass)", "branch", "~DEFAULT_BRANCH", fixed),
        ruleset("main: pull request (admin push bypass)", "branch", "~DEFAULT_BRANCH", [pull], ADMIN),
        ruleset("Protect release tags", "tag", "refs/tags/v*", [{"type": "deletion"}, {"type": "update"}]),
    ]


def covers(want, have):
    """True if `have` contains everything in `want`; GitHub adds fields of its own."""
    if isinstance(want, dict):
        return isinstance(have, dict) and all(k in have and covers(v, have[k]) for k, v in want.items())
    if isinstance(want, list):
        return isinstance(have, list) and len(want) == len(have) and all(any(covers(w, h) for h in have) for w in want)
    return want == have


def settings(cfg):
    return {"allow_rebase_merge": True, "allow_squash_merge": bool(cfg.get("squash")), "allow_merge_commit": False,
            "delete_branch_on_merge": True}


def run(repo, cfg, apply):
    base, diffs = f"repos/{repo}", []

    def fix(what, path, method, body=None):
        diffs.append(what)
        if apply:
            gh(path, method, body)

    info = gh(base)
    wrong = {k: v for k, v in settings(cfg).items() if info.get(k) != v}
    if wrong:
        fix(f"settings {wrong}", base, "PATCH", wrong)
    if not info["private"]:
        scan = info.get("security_and_analysis") or {}
        off = [k for k in ("secret_scanning", "secret_scanning_push_protection")
               if scan.get(k, {}).get("status") != "enabled"]
        if off:
            fix(f"off: {', '.join(off)}", base, "PATCH", {"security_and_analysis": {k: {"status": "enabled"} for k in off}})
        if not gh(f"{base}/private-vulnerability-reporting")["enabled"]:
            fix("off: private vulnerability reporting", f"{base}/private-vulnerability-reporting", "PUT")
    if gh(f"{base}/vulnerability-alerts", ok_missing=True) is None:
        fix("off: vulnerability alerts", f"{base}/vulnerability-alerts", "PUT")
    actions = gh(f"{base}/actions/permissions")
    if not actions.get("sha_pinning_required"):
        fix("actions need no commit SHA", f"{base}/actions/permissions", "PUT",
            {"enabled": actions["enabled"], "allowed_actions": actions["allowed_actions"], "sha_pinning_required": True})

    if gh(f"{base}/contents/renovate.json", ok_missing=True) is None:
        diffs.append("no renovate.json (add it with a pull request)")

    if cfg.get("rules", True):
        have = {r["name"]: r["id"] for r in gh(f"{base}/rulesets?includes_parents=false")}
        for want in rulesets(cfg):
            rid = have.pop(want["name"], None)
            if rid is None:
                fix(f"ruleset missing: {want['name']}", f"{base}/rulesets", "POST", want)
            elif not covers(want, gh(f"{base}/rulesets/{rid}")):
                fix(f"ruleset differs: {want['name']}", f"{base}/rulesets/{rid}", "PUT", want)
        diffs += [f"extra ruleset (left alone): {name}" for name in have]
    return diffs


def main(argv):
    if len(argv) < 2 or argv[1] not in ("check", "apply") or (argv[1] == "apply" and len(argv) < 3):
        sys.exit(__doc__)
    repos = json.loads((pathlib.Path(__file__).parent / "repos.json").read_text())
    failed = False
    for repo in argv[2:] or repos:
        try:
            diffs = run(repo, repos[repo], argv[1] == "apply")
        except RuntimeError as e:
            diffs, failed = [f"ERROR {e}"], True
        print(f"{repo}: {'ok' if not diffs else ''}" + "".join(f"\n  {d}" for d in diffs))
    sys.exit(failed)


if __name__ == "__main__":
    main(sys.argv)
