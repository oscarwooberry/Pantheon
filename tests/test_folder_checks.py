"""Tests for check_folder.py and session_brief.py on a copy of a scaffolded folder.
Usage: python3 -I -B test_folder_checks.py <scaffolded folder> <scratch dir for the copy>
Each case states the expected result; the script exits 1 if any expectation fails."""
import os
import re
import shutil
import subprocess
import sys
import time

src, work = sys.argv[1], sys.argv[2]
failures = []


def expect(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        failures.append(name)


ENV = {k: v for k, v in os.environ.items() if k not in ("RULES_DIR", "RULES_UNLOCK")}


def run(root, tool, *args, stdin_text=None):
    feed = {"input": stdin_text} if stdin_text is not None else {"stdin": subprocess.DEVNULL}
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(root, "tools", tool), *args],
                       capture_output=True, text=True, env=ENV, **feed)
    return p.returncode, p.stdout + p.stderr


def fresh(name):
    dst = os.path.join(work, name)
    if os.path.exists(dst):
        os.rename(dst, dst + ".superseded_" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    shutil.copytree(src, dst)
    return dst


CARD = """# demo — Live State Card (edit in place)
Updated: {upd} | Machine: laptop | Agent: claude/main
Branch/Head: N/A

## Live Status (current facts only)
- Draft 2 of the report is written; numbers re-read from results/run3.json (sha256 0f3a...)
- Second fact

## Running Jobs (remove when finished)
- None

## Waiting on Alex (exact phrase)
- `send draft` — emails draft 2 to the team; default: not sent
- `run ablation` — starts the 2 h ablation; default: not run

## Next Concrete Steps
1. Finish figures

## Pointers
- results/
"""

now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

# 0. a fresh scaffold: no FAIL; the WARNs name the blanks and the missing card; private/ is owner-only
r = fresh("fresh")
code, out = run(r, "check_folder.py")
print("----- check_folder on a fresh scaffold -----\n" + out + "-----")
expect("fresh scaffold -> exit 0, last line starts with '0 fail'",
       code == 0 and out.strip().splitlines()[-1].startswith("0 fail"), out)
expect("fresh scaffold -> WARN: no state card yet", "WARN  no live state card" in out, out)
expect("fresh scaffold -> WARN: blanks in CORE.md", re.search(r"WARN  CORE\.md: \d+ blank", out), out)
expect("fresh scaffold -> WARN: blanks in private/PRIVATE.md", "WARN  private/PRIVATE.md:" in out, out)
expect("fresh scaffold -> private/ owner-only, set by the scaffold", "PASS  private/ is readable by its owner only" in out, out)

# 0b. every blank filled, one card, one scan term -> 0 fail, 0 warn
r = fresh("filled")
for dirpath, dirnames, filenames in os.walk(r):
    for fn in filenames:
        if fn.endswith((".md", ".txt")):
            path = os.path.join(dirpath, fn)
            text = open(path, encoding="utf-8").read()
            new = re.sub(r"<FILL:[^>\n]*>", "filled", text).replace("<OWNER>", "Alex")
            if new != text:
                open(path, "w", encoding="utf-8").write(new)
with open(os.path.join(r, "private", "scan_terms.txt"), "a") as f:
    f.write("zebra-project\n")
code, out = run(r, "check_folder.py")
expect("all blanks filled but no card -> still the card WARN", "no live state card" in out, out)
open(os.path.join(r, "projects", "state", "demo.md"), "w").write(
    "# demo — Live State Card\nUpdated: " + now + " | Machine: laptop | Agent: claude\n\n## Live Status\n- fine\n")
code, out = run(r, "check_folder.py")
expect("filled folder -> PASS no blanks left", "PASS  no blanks left to fill" in out, out)
expect("filled folder -> last line '0 fail, 0 warn'", out.strip().splitlines()[-1] == "0 fail, 0 warn", out)

# 1. a good card, a private term in a shared file, an unrouted topic, a broken router path, an old staged item
r = fresh("neg1")
open(os.path.join(r, "projects", "state", "demo.md"), "w").write(CARD.format(upd=now))
with open(os.path.join(r, "private", "scan_terms.txt"), "a") as f:
    f.write("zebra-project\n")
open(os.path.join(r, "ideas", "IDEAS.md"), "a").write("- **leak** — notes on Zebra-Project go here\n")
open(os.path.join(r, "topics", "gpu.md"), "w").write("# GPU\n")
core = os.path.join(r, "CORE.md")
open(core, "a").write("| Extra | `topics/missing.md` |\n")
staged = os.path.join(r, "cache", "staging", "old_candidate.md")
open(staged, "w").write("x\n")
old = time.time() - 72 * 3600
os.utime(staged, (old, old))
code, out = run(r, "check_folder.py")
expect("private term found -> FAIL by number, term not printed",
       "contains private term #1" in out and "zebra" not in out.lower(), out)
expect("broken router path -> FAIL", "routes to topics/missing.md" in out, out)
expect("unrouted topic -> WARN", "topics/gpu.md is not in the CORE.md router" in out, out)
expect("old staging item -> WARN", "older than 48 h" in out, out)
expect("good card -> PASS", "state card demo.md:" in out and "PASS  state card demo.md" in out, out)
expect("exit code 1 on FAIL", code == 1, code)

# 2. oversized and stale card; CORE over budget; open proposals counted
r = fresh("neg2")
big = CARD.format(upd="2025-01-01T00:00:00Z") + "".join(f"- filler line {i} " + "x" * 60 + "\n" for i in range(70))
open(os.path.join(r, "projects", "state", "big.md"), "w").write(big)
open(os.path.join(r, "CORE.md"), "a").write("\n" + "- padding rule\n" * 400)
open(os.path.join(r, "improve", "PROPOSALS.md"), "a").write(
    "\n### 2026-01-01T00:00:00Z | laptop/claude | tighten\nTrigger: t\nChange: c\nStatus: open\n"
    "\n### 2026-01-02T00:00:00Z | laptop/claude | add\nTrigger: t\nChange: c\nStatus: open\n"
    "Status: applied 2026-01-03T00:00:00Z, owner OK at 2026-01-03T00:00:00Z, by claude\n")
code, out = run(r, "check_folder.py")
expect("oversized card -> FAIL", "state card big.md:" in out and "FAIL  state card big.md" in out, out)
expect("stale card -> WARN", "last updated" in out, out)
expect("CORE over 6500 bytes -> FAIL", "FAIL  CORE.md is" in out, out)
expect("one open, one applied proposal -> 1 open", "1 open proposal(s)" in out, out)

# 3. missing required file
r = fresh("neg3")
os.rename(os.path.join(r, "improve", "README.md"), os.path.join(r, "improve", "README.md.superseded_test"))
code, out = run(r, "check_folder.py")
expect("missing improve/README.md -> FAIL", "missing improve/README.md" in out and code == 1, out)

# 4. the brief with a card, after a compaction, and the byte cap
r = fresh("brief")
open(os.path.join(r, "projects", "state", "demo.md"), "w").write(CARD.format(upd=now))
open(os.path.join(r, "improve", "PROPOSALS.md"), "a").write(
    "\n### 2026-01-01T00:00:00Z | laptop/claude | tighten\nTrigger: t\nChange: c\nStatus: open\n")
code, out = run(r, "session_brief.py", "--event", "compact")
print("----- brief after a compaction -----\n" + out + "-----")
expect("brief exit 0", code == 0, code)
expect("compaction reminder printed first", out.splitlines()[2].startswith("Context was just compacted"), out)
expect("card line with first status", "- demo (updated " in out and "Draft 2 of the report" in out, out)
expect("counts: 0 running ('None' ignored), 2 waiting", "running jobs: 0 | waiting on owner: 2" in out, out)
expect("1 open proposal in queue", "Queue: 1 open proposal(s)" in out, out)
for i in range(40):
    open(os.path.join(r, "projects", "state", f"p{i:02d}.md"), "w").write(CARD.format(upd=now))
code, out = run(r, "session_brief.py")
expect("brief capped near 2000 bytes and says so",
       len(out.encode()) < 2100 and "[brief cut at 2000 bytes" in out, len(out.encode()))
code, out = run(r, "session_brief.py", "--root", os.path.join(work, "does_not_exist"))
expect("missing folder -> still exit 0, says CORE.md is missing", code == 0 and "CORE.md is missing" in out, out)

# 5. a card copied straight from the template counts no jobs and no waiting items
r = fresh("tmplcard")
t = open(os.path.join(r, "projects", "state", "_TEMPLATE.md"), encoding="utf-8").read()
open(os.path.join(r, "projects", "state", "fromtemplate.md"), "w").write(t.replace("<YYYY-MM-DDTHH:MM:SSZ>", now))
code, out = run(r, "session_brief.py")
expect("template card -> 0 running, 0 waiting", "running jobs: 0 | waiting on owner: 0" in out, out)
expect("template card -> (no status line)", "(no status line)" in out, out)

# 6. the event comes from the hook's JSON on stdin when --event is not given
code, out = run(r, "session_brief.py", stdin_text='{"hook_event_name": "SessionStart", "source": "compact"}')
expect("source=compact on stdin -> event=compact and the reminder",
       "event=compact" in out and "Context was just compacted" in out, out)
code, out = run(r, "session_brief.py", stdin_text='{"hook_event_name": "SessionStart", "source": "resume"}')
expect("source=resume on stdin -> event=resume, no reminder",
       "event=resume" in out and "Context was just compacted" not in out, out)
code, out = run(r, "session_brief.py", stdin_text='{"source": "clear"}')
expect("source=clear on stdin -> event=clear", "event=clear" in out, out)
code, out = run(r, "session_brief.py")
expect("empty stdin -> event=startup", "event=startup" in out, out)
code, out = run(r, "session_brief.py", "--event", "compact", stdin_text='{"source": "startup"}')
expect("--event wins over stdin", "event=compact" in out, out)

# 7. a context file beside a card is background, not a card; waiting items carry the date they were asked
r = fresh("context")
today = time.strftime("%Y-%m-%d", time.gmtime())
old_day = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 10 * 86400))
open(os.path.join(r, "projects", "state", "demo.md"), "w").write(
    "# demo — Live State Card\nUpdated: " + now + " | Machine: laptop | Agent: claude\n\n## Live Status\n- fine\n\n"
    "## Waiting on Alex (exact phrase, what it does, default, date asked)\n"
    f"- `send draft` — emails draft 2; default: not sent (asked {today})\n"
    f"- `run ablation` — starts the ablation; default: not run (asked {old_day})\n"
    "- `pick venue` — chooses where to submit; default: none chosen\n"
    "\n## Pointers\n- Background: demo.context.md\n")
open(os.path.join(r, "projects", "state", "demo.context.md"), "w").write(
    "# demo — background\n" + "".join(f"- background line {i} " + "y" * 80 + "\n" for i in range(80)))
code, out = run(r, "check_folder.py")
expect("context file (7 KB, 81 lines) is not checked as a card", "demo.context" not in out, out)
expect("waiting item asked 10 days ago -> WARN", "a waiting item was asked 10 days ago" in out and "run ablation" in out, out)
expect("undated waiting item -> WARN", "a waiting item has no ask date" in out and "pick venue" in out, out)
expect("waiting item asked today -> no WARN", "send draft" not in out, out)
code, out = run(r, "session_brief.py")
expect("brief lists the card but not the context file", "- demo (updated " in out and "demo.context" not in out, out)
expect("brief counts the item asked over 7 days ago", "waiting on owner: 3 (1 asked over 7 days ago" in out, out)

# 8. when the brief itself fails, Claude Code sees the message on stdout; JSON harnesses keep stdout clean
FORCE = ("import os, runpy, sys\n"
         "def boom(*a, **k):\n    raise RuntimeError('forced test failure')\n"
         "os.listdir = os.scandir = boom\n"
         "script = sys.argv[1]\nsys.argv = [script] + sys.argv[2:]\n"
         "runpy.run_path(script, run_name='__main__')\n")
brief = os.path.join(r, "tools", "session_brief.py")
for extra, stream in (([], "stdout"), (["--harness", "claude"], "stdout"),
                      (["--harness", "codex"], "stderr"), (["--harness=cursor"], "stderr")):
    p = subprocess.run([sys.executable, "-I", "-B", "-c", FORCE, brief, "--root", r, *extra],
                       capture_output=True, text=True, env=ENV, stdin=subprocess.DEVNULL)
    shown, other = (p.stdout, p.stderr) if stream == "stdout" else (p.stderr, p.stdout)
    expect(f"brief failure with {extra or 'no --harness'} -> exit 0, message on {stream} only",
           p.returncode == 0 and "Pantheon brief failed: forced test failure" in shown
           and "Pantheon brief failed" not in other, (p.returncode, p.stdout, p.stderr))

print(f"\n{len(failures)} failed expectation(s)")
sys.exit(1 if failures else 0)
