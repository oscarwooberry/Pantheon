#!/usr/bin/env python3
"""Create a knowledge folder from the file templates in BLUEPRINT.md.

Every '#### File: `<path>`' heading in the blueprint is followed by a template fenced with
four backticks, and '#### Directories' lists folders to create. A heading or a directory
line may end with '(optional: <part>)'; those are created only when --with names the part.
Existing files are never overwritten: they are kept and listed. Markdown and text templates
get the owner's name and the folder's path filled in; scripts are copied exactly as written.
A private/ folder created here is made readable by its owner only.

It then prints the blanks left in each new file (<FILL: ...> markers, and <OWNER> when
--owner is not given) and the next steps with the folder's real paths filled in: router
rows for the optional parts, the adapter for each agent tool named in --tools, and the hook
settings for each supported agent tool.

Usage:
  python3 scaffold.py --target ~/rules [--owner "Alex"] [--with research,papers,coverage]
                      [--tools claude,codex,gemini,antigravity,cursor] [--dry-run]
  python3 scaffold.py --list
Without the skill, add --blueprint PANTHEON_BLUEPRINT.md (the standalone blueprint file).
Standard library only.
"""
import argparse
import json
import os
import re
import shlex
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_BLUEPRINT = os.path.join(os.path.dirname(HERE), "references", "BLUEPRINT.md")
HEAD = re.compile(r"^#### (?:File: `([^`]+)`|(Directories))(?:\s+\(optional: ([a-z-]+)\))?\s*$")
DIR_LINE = re.compile(r"^\s*([^\s(]+)\s*(?:\(optional: ([a-z-]+)\))?\s*$")
BLANK = re.compile(r"<FILL:[^>\n]*>|<OWNER>")
TOOLS = ("claude", "codex", "gemini", "antigravity", "cursor")
ROUTER_ROWS = {
    "coverage": "| Migrating an older instruction file | `COVERAGE.md` |",
    "papers": "| Work on a paper, report or other deliverable | its digest in `papers/` (made from `papers/_TEMPLATE.md`) |",
    "research": "| Designing an experiment; prior results, dead ends, quirks | `memory/research/README.md` |",
}


def parse(text):
    """Return (kind, path, optional_part, body) for every template block, in order."""
    lines = text.split("\n")
    blocks, i = [], 0
    while i < len(lines):
        m = HEAD.match(lines[i])
        if not m:
            i += 1
            continue
        if i + 1 >= len(lines) or not lines[i + 1].startswith("````"):
            sys.exit(f"blueprint line {i + 1}: a template heading must be followed by a ```` fence")
        j = i + 2
        while j < len(lines) and lines[j] != "````":
            j += 1
        if j >= len(lines):
            sys.exit(f"blueprint line {i + 1}: the template's fence is never closed")
        blocks.append(("dirs" if m.group(2) else "file", m.group(1), m.group(3), "\n".join(lines[i + 2:j])))
        i = j + 1
    return blocks


def adapter_lines(tools, core_shown, core_abs):
    """One wiring instruction per agent tool, with the owner's paths filled in."""
    def exists(path):
        return os.path.lexists(os.path.expanduser(path))

    keep = "it exists: add the line at its top and keep the rest"
    pointer = f"Before any task, read {core_abs} and follow its router."
    out = []
    if "claude" in tools:
        out.append(f"Claude Code: the line @{core_shown} in ~/.claude/CLAUDE.md "
                   f"({keep if exists('~/.claude/CLAUDE.md') else 'create the file'}).")
    if "codex" in tools:
        if exists("~/.codex/AGENTS.md"):
            out.append(f'Codex CLI: the line "{pointer}" in ~/.codex/AGENTS.md ({keep}; a symlink to CORE.md '
                       "is only for a new file).")
        else:
            out.append(f"Codex CLI: mkdir -p ~/.codex && ln -s {shlex.quote(core_abs)} ~/.codex/AGENTS.md")
    if "gemini" in tools:
        out.append(f'Gemini CLI: the line "{pointer}" in ~/.gemini/GEMINI.md '
                   f"({keep if exists('~/.gemini/GEMINI.md') else 'run mkdir -p ~/.gemini, then create the file'}). "
                   "Use this pointer, not a symlink: /memory add writes into this file.")
    if "antigravity" in tools:
        out.append(f'Antigravity: keep existing guidance in ~/.gemini/config/AGENTS.md and add: "{pointer}"')
    if "cursor" in tools:
        out.append(f'Cursor: Settings > Rules > User Rules: "{pointer}"')
    return out


def print_promotion_hooks(tools, target):
    brief = f"python3 {shlex.quote(os.path.join(target, 'tools', 'session_brief.py'))} --promote --root {shlex.quote(target)}"
    if "codex" in tools:
        hooks = {"hooks": {
            "SessionStart": [{"matcher": "startup|resume|clear|fork", "hooks": [
                {"type": "command", "command": brief + " --harness codex"}]}],
            "PostCompact": [{"hooks": [
                {"type": "command", "command": brief + " --harness codex --event compact"}]}],
        }}
        print("Optional Codex promotion hooks: merge into ~/.codex/hooks.json after the folder check. "
              "Keep existing entries and review these definitions in Settings > Hooks or /hooks.")
        print(json.dumps(hooks, indent=2))
    if "antigravity" in tools:
        hooks = {"pantheon": {"SessionStart": [
            {"type": "command", "command": brief + " --harness antigravity"}
        ]}}
        print("Optional Antigravity promotion hook: merge into ~/.gemini/config/hooks.json after "
              "the folder check. Keep existing entries and verify it in a new conversation.")
        print(json.dumps(hooks, indent=2))

    if "gemini" in tools:
        hooks = {"hooksConfig": {"enabled": True}, "hooks": {
            "SessionStart": [{"hooks": [
                {"type": "command", "name": "pantheon-promotion", "command": brief + " --harness gemini"}]}],
            "PreCompress": [{"hooks": [
                {"type": "command", "name": "pantheon-promotion", "command": brief + " --harness gemini --event compact"}]}],
        }}
        print("Optional Gemini CLI promotion hooks: merge into ~/.gemini/settings.json after the folder "
              "check. Keep existing entries and verify the hook in a new session.")
        print(json.dumps(hooks, indent=2))
    if "cursor" in tools:
        hooks = {"version": 1, "hooks": {
            "sessionStart": [{"command": brief + " --harness cursor"}],
            "preCompact": [{"command": brief + " --harness cursor --event compact"}],
        }}
        print("Optional Cursor promotion hooks: merge into ~/.cursor/hooks.json after the folder "
              "check. Keep existing entries and verify the hook in a new agent session.")
        print(json.dumps(hooks, indent=2))


def main():
    ap = argparse.ArgumentParser(description="Create a knowledge folder from the BLUEPRINT.md templates.")
    ap.add_argument("--target", help="folder to create or complete, e.g. ~/rules")
    ap.add_argument("--owner", default="", help="name that replaces <OWNER> in the templates")
    ap.add_argument("--with", dest="parts", default="", help="optional parts, comma-separated")
    ap.add_argument("--tools", default="claude", help="agent tools to wire, comma-separated: " + ", ".join(TOOLS))
    ap.add_argument("--blueprint", default=DEFAULT_BLUEPRINT)
    ap.add_argument("--dry-run", action="store_true", help="show what would be created; write nothing")
    ap.add_argument("--list", action="store_true", help="list the templates, optional parts and tools")
    a = ap.parse_args()

    if not os.path.isfile(a.blueprint):
        ap.error(f"blueprint not found: {a.blueprint}; pass --blueprint with the path of the blueprint file")
    with open(a.blueprint, encoding="utf-8") as f:
        blocks = parse(f.read())
    known = {b[2] for b in blocks if b[2]}
    for kind, _, _, body in blocks:
        if kind == "dirs":
            known |= {m.group(2) for m in map(DIR_LINE.match, body.splitlines()) if m and m.group(2)}
    if a.list:
        for kind, path, part, _ in blocks:
            if kind == "file":
                print(f"{path}{'  (optional: ' + part + ')' if part else ''}")
        print("optional parts: " + ", ".join(sorted(known)))
        print("tools: " + ", ".join(TOOLS))
        return 0
    if not a.target:
        ap.error("--target is required")
    parts = {p.strip() for p in a.parts.split(",") if p.strip() and p.strip().lower() != "none"}
    if parts - known:
        ap.error(f"unknown optional part(s): {', '.join(sorted(parts - known))}; known: {', '.join(sorted(known))}")
    tools = [t.strip().lower() for t in a.tools.split(",") if t.strip()]
    if set(tools) - set(TOOLS):
        ap.error(f"unknown tool(s): {', '.join(sorted(set(tools) - set(TOOLS)))}; known: {', '.join(TOOLS)}")

    target = os.path.abspath(os.path.expanduser(a.target))
    home = os.path.abspath(os.path.expanduser("~"))
    if target in (home, os.path.dirname(home), os.sep):
        ap.error("choose a folder of its own, such as ~/rules")
    if os.path.exists(target) and not os.path.isdir(target):
        ap.error(f"{target} exists and is not a folder")
    shown = "~" + target[len(home):] if target.startswith(home + os.sep) else target

    def fill(body):
        body = body.replace("~/rules", shown)
        return body.replace("<OWNER>", a.owner) if a.owner else body

    created, kept, new_dirs, blanks = [], [], [], []
    for kind, path, part, body in blocks:
        if part and part not in parts:
            continue
        if kind == "dirs":
            for line in body.splitlines():
                m = DIR_LINE.match(line)
                if not m or (m.group(2) and m.group(2) not in parts):
                    continue
                d = os.path.join(target, m.group(1))
                if not os.path.isdir(d):
                    new_dirs.append(m.group(1))
                    if not a.dry_run:
                        os.makedirs(d, exist_ok=True)
            continue
        dest = os.path.normpath(os.path.join(target, path))
        if not dest.startswith(target + os.sep):
            sys.exit(f"template path {path} would land outside the target folder")
        if os.path.exists(dest):
            kept.append(path)
            continue
        is_doc = path.endswith((".md", ".txt"))
        text = fill(body) if is_doc else body  # scripts are copied exactly as written
        created.append(path)
        n = len(BLANK.findall(text)) if is_doc and not path.endswith("_TEMPLATE.md") else 0
        if n:
            blanks.append((path, n))
        if not a.dry_run:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "x", encoding="utf-8") as f:  # "x" never overwrites
                f.write(text + ("\n" if text else ""))

    verb = "Would create" if a.dry_run else "Created"
    print(f"{verb} {len(created)} file(s) and {len(new_dirs)} folder(s) in {target}; kept {len(kept)} existing file(s).")
    for p in created:
        print(f"  + {p}")
    for p in kept:
        print(f"  = {p} (exists; left unchanged)")
    if a.dry_run:
        print_promotion_hooks(tools, target)
        return 0

    private = os.path.join(target, "private")
    if os.name == "posix" and os.path.isdir(private):
        if "private" in new_dirs:
            os.chmod(private, 0o700)
            print("private/ is readable by its owner only (mode 700).")
        elif stat.S_IMODE(os.stat(private).st_mode) & 0o077:
            print(f"private/ can be read by other users; the owner should run: chmod 700 {shlex.quote(private)}")
    if re.search(r"\s", target):
        print("Note: the folder's path contains a space; imports and hook commands work best without one.")

    total = sum(n for _, n in blanks)
    print(f"\n{total} blank(s) to fill in the new files:" if total else "\nNo blanks to fill in the new files.")
    for path, n in blanks:
        print(f"  {path}: {n}")

    def q(rel):
        return shlex.quote(os.path.join(target, rel))

    core_abs = os.path.join(target, "CORE.md")
    print("\nNext steps (show them to the owner; a change to an agent tool's configuration needs the owner's yes):")
    print("1. Fill CORE.md with the owner, blank by blank; trim the starter topic files; write a state card for "
          "each active project. The owner fills private/ themselves.")
    rows = [ROUTER_ROWS[p] for p in sorted(parts) if p in ROUTER_ROWS]
    if rows:
        print("2. Add these rows to the router table at the end of CORE.md:")
        for row in rows:
            print("   " + row)
    else:
        print("2. Add a router row to CORE.md for every topic file you add.")
    print("3. Wire each agent tool. Where its instruction file already exists, keep it: add the line at its top "
          "and leave the rest; its rules move into the folder later (note where each went in COVERAGE.md). "
          "Never overwrite or delete it.")
    for line in adapter_lines(tools, os.path.join(shown, "CORE.md"), core_abs):
        print("   " + line)
    if "claude" in tools:
        print(f"   Claude Code write access: add {json.dumps(target)} to permissions.additionalDirectories "
              "in ~/.claude/settings.json.")
    if "codex" in tools:
        print("   Codex write access: add the folder to the sandbox's writable roots in ~/.codex/config.toml "
              "(see the Codex documentation for the current key).")
    print("   Then fill README.md's Wiring section with what was wired.")
    print(f"4. Check: python3 {q('tools/check_folder.py')}")
    print("   Its last line must start with 0 fail; each WARN names something still open.")
    print(f"   Promotion: python3 {q('tools/promote.py')} --dry-run must say there are no candidates yet. "
          "Without the hooks, agents run it themselves after staging (CORE.md section 4).")
    if "claude" in tools:
        brief, guard = f"python3 {q('tools/session_brief.py')} --promote", f"python3 {q('tools/guard.py')}"
        hooks = {"hooks": {
            "SessionStart": [
                {"matcher": "startup|resume|clear", "hooks": [{"type": "command", "command": brief}]},
                {"matcher": "compact", "hooks": [{"type": "command", "command": brief + " --event compact"}]}],
            "PreToolUse": [
                {"matcher": "Edit|Write|MultiEdit|NotebookEdit|Bash", "hooks": [{"type": "command", "command": guard}]}]}}
        print("5. Optional Claude Code hooks, wired last, once the check passes: they may take effect at once, and "
              "from then on fixing a protected file needs a session started with RULES_UNLOCK=1. They go in "
              "~/.claude/settings.json, so they run in every project: merge this in, keeping every entry already "
              "there. The first two promote checked candidates from cache/staging/ into memory and print the "
              "brief at each session start; the third is the guard:")
        print(json.dumps(hooks, indent=2))
        payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": core_abs}})
        print("   Then test the guard without editing anything; this must print the block message and 2:")
        print(f"   echo {shlex.quote(payload)} | {guard}; echo $?")
    print_promotion_hooks(tools, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
