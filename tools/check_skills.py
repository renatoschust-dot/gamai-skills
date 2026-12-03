#!/usr/bin/env python3
"""Check every skill in this repository: frontmatter, name/folder agreement, required sections.

There was no runner here, so "10 skills, all valid" was a claim from an ad-hoc script in a chat. A skill that
ships with a broken frontmatter is a skill an agent cannot load, and nobody would notice until a user did.

    python3 tools/check_skills.py            # exit 0 = every skill valid
    python3 tools/check_skills.py --json

Rules, all sourced from what the harness actually parses:
  * every `skills/<dir>/SKILL.md` starts with a `---` frontmatter block
  * it has `name` and `description`; `name` equals the directory name
  * `description` is one line, 20-1024 characters (it is what the model sees before deciding to load)
  * the body has at least one `# ` heading
  * no tabs in the frontmatter (YAML forbids them)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(ROOT, "skills")


def parse(path: str) -> tuple[dict, str, list[str]]:
    """Return (frontmatter, body, problems) for one SKILL.md."""
    problems: list[str] = []
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if not text.startswith("---"):
        return {}, text, ["no frontmatter: the file does not start with ---"]
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text, ["frontmatter is not closed with ---"]
    raw = text[3:end].strip("\n")
    body = text[end + 4:]
    if "\t" in raw:
        problems.append("tab character in frontmatter (YAML forbids it)")
    fields = {}
    for line in raw.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not m:
            continue
        key, value = m.group(1), m.group(2).strip()
        if value.startswith('"') and value.endswith('"') and len(value) > 1:
            value = value[1:-1]
        elif value.startswith("'") and value.endswith("'") and len(value) > 1:
            value = value[1:-1]
        fields[key] = value
    return fields, body, problems


def check(skill_dir: str) -> dict:
    path = os.path.join(SKILLS, skill_dir, "SKILL.md")
    name = skill_dir
    result = {"skill": name, "ok": True, "problems": []}
    if not os.path.isfile(path):
        result.update(ok=False, problems=["SKILL.md missing"])
        return result
    fields, body, problems = parse(path)
    if not fields:
        result.update(ok=False, problems=problems or ["empty frontmatter"])
        return result
    if not fields.get("name"):
        problems.append("frontmatter has no name")
    elif fields["name"] != name:
        problems.append("name %r does not match the folder %r" % (fields["name"], name))
    description = fields.get("description", "")
    if not description:
        problems.append("frontmatter has no description")
    elif not 20 <= len(description) <= 1024:
        problems.append("description is %d characters (20-1024)" % len(description))
    elif "\n" in description:
        problems.append("description spans more than one line")
    if not re.search(r"^#\s+\S", body, re.M):
        problems.append("body has no '# ' heading")
    result.update(ok=not problems, problems=problems, description=description[:80])
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not os.path.isdir(SKILLS):
        print("no skills/ directory next to tools/", file=sys.stderr)
        return 2
    dirs = sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))
    results = [check(d) for d in dirs]
    bad = [r for r in results if not r["ok"]]
    if args.json:
        print(json.dumps({"count": len(results), "bad": bad, "results": results}, indent=1))
    else:
        for r in results:
            print("%-5s %-28s %s" % ("ok" if r["ok"] else "FAIL", r["skill"],
                                     "" if r["ok"] else "; ".join(r["problems"])))
        print("\n%d skills, %d invalid" % (len(results), len(bad)))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
