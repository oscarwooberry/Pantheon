"""Tests for guard.py: feeds Claude Code style hook payloads and checks allow (exit 0) or block (exit 2).
Usage: python3 -I -B test_guard.py <scaffolded folder>
The folder path is filled into each payload; a fake HOME keeps the agent-config paths inside the test.
Nothing here is executed: each command is only handed to the guard as text."""
import json
import os
import subprocess
import sys
import tempfile

root = os.path.realpath(sys.argv[1])
guard = os.path.join(root, "tools", "guard.py")
fake_home = os.path.realpath(tempfile.mkdtemp(prefix="guard_home_"))
os.makedirs(os.path.join(fake_home, ".claude"), exist_ok=True)
outside = os.path.join(fake_home, "project")
os.makedirs(outside, exist_ok=True)
R = root
P = os.path.dirname(R)  # the folder above the knowledge folder
probe = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": f"{R}/CORE.md"}})

CASES = [
    # (name, expected exit, tool, input, cwd, extra env)
    ("Edit CORE.md", 2, "Edit", {"file_path": f"{R}/CORE.md"}, outside, {}),
    ("Write private/x.md", 2, "Write", {"file_path": f"{R}/private/x.md"}, outside, {}),
    ("Write tools/new.py", 2, "Write", {"file_path": f"{R}/tools/new.py"}, outside, {}),
    ("Edit improve/README.md", 2, "Edit", {"file_path": f"{R}/improve/README.md"}, outside, {}),
    ("Edit topics/_TEMPLATE.md", 2, "Edit", {"file_path": f"{R}/topics/_TEMPLATE.md"}, outside, {}),
    ("Edit relative CORE.md from the folder", 2, "Edit", {"file_path": "CORE.md"}, R, {}),
    ("Edit ~/.claude/settings.json", 2, "Edit", {"file_path": "~/.claude/settings.json"}, outside, {}),
    ("Edit ~/.codex/AGENTS.md", 2, "Edit", {"file_path": "~/.codex/AGENTS.md"}, outside, {}),
    ("Edit topics/security.md (not protected)", 0, "Edit", {"file_path": f"{R}/topics/security.md"}, outside, {}),
    ("Write a state card", 0, "Write", {"file_path": f"{R}/projects/state/demo.md"}, outside, {}),
    ("Append to PROPOSALS.md", 0, "Edit", {"file_path": f"{R}/improve/PROPOSALS.md"}, outside, {}),
    ("Edit a file outside the folder", 0, "Edit", {"file_path": f"{outside}/notes.md"}, outside, {}),
    ("NotebookEdit in hooks/", 2, "NotebookEdit", {"notebook_path": f"{R}/hooks/x.ipynb"}, outside, {}),
    ("Edit CORE.md with RULES_UNLOCK=1", 0, "Edit", {"file_path": f"{R}/CORE.md"}, outside, {"RULES_UNLOCK": "1"}),
    # reading and copying out stay allowed
    ("Bash cat CORE.md", 0, "Bash", {"command": f"cat {R}/CORE.md"}, outside, {}),
    ("Bash grep in tools", 0, "Bash", {"command": f"grep -n def {R}/tools/guard.py | head -3"}, outside, {}),
    ("Bash sed -n reads CORE.md", 0, "Bash", {"command": f"sed -n 1,5p {R}/CORE.md"}, outside, {}),
    ("Bash cat CORE.md > copy outside", 0, "Bash", {"command": f"cat {R}/CORE.md > {outside}/copy.md 2>&1"}, outside, {}),
    ("Bash cp CORE.md to a copy outside", 0, "Bash", {"command": f"cp {R}/CORE.md {outside}/core_copy.md"}, outside, {}),
    ("Bash cp a file into the folder above", 0, "Bash", {"command": f"cp {outside}/a.txt {P}"}, outside, {}),
    ("Bash mv a file into the folder above", 0, "Bash", {"command": f"mv {outside}/a.txt {P}/"}, outside, {}),
    ("Bash heredoc that names CORE.md, written outside", 0, "Bash",
     {"command": f"cat > {outside}/notes.md <<'EOF'\nRemember: sed -i edits {R}/CORE.md\nEOF"}, outside, {}),
    ("Bash find -exec cat (reads only)", 0, "Bash", {"command": f"find {R} -name '*.md' -exec cat {{}} +"}, outside, {}),
    ("Bash ls", 0, "Bash", {"command": "ls -la"}, R, {}),
    # writing protected files
    ("Bash sed -i on CORE.md", 2, "Bash", {"command": f"sed -i 's/a/b/' {R}/CORE.md"}, outside, {}),
    ("Bash echo >> CORE.md", 2, "Bash", {"command": f"echo hi >> {R}/CORE.md"}, outside, {}),
    ("Bash echo>CORE.md (no spaces)", 2, "Bash", {"command": "echo hi>CORE.md"}, R, {}),
    ("Bash heredoc written into CORE.md", 2, "Bash", {"command": f"cat > {R}/CORE.md <<'EOF'\nnew rules\nEOF"}, outside, {}),
    ("Bash tee into hooks", 2, "Bash", {"command": f"printf x | tee {R}/hooks/after_compaction.txt"}, outside, {}),
    ("Bash cp over tools/guard.py", 2, "Bash", {"command": f"cp {outside}/x.py {R}/tools/guard.py"}, outside, {}),
    ("Bash truncate CORE.md", 2, "Bash", {"command": f"truncate -s 0 {R}/CORE.md"}, outside, {}),
    ("Bash $HOME settings edit", 2, "Bash", {"command": "sed -i 's/x/y/' $HOME/.claude/settings.json"}, outside, {}),
    ("Bash ln -s CORE.md as the Codex adapter", 2, "Bash", {"command": f"ln -s {R}/CORE.md ~/.codex/AGENTS.md"}, outside, {}),
    ("Bash python writing via redirect into tools", 2, "Bash", {"command": f"python3 {R}/tools/check_folder.py > {R}/tools/out.txt"}, outside, {}),
    # deleting, moving or overwriting the folder or a folder that holds protected files
    ("Bash rm -rf the folder", 2, "Bash", {"command": f"rm -rf {R}"}, outside, {}),
    ("Bash rm -rf the folder above", 2, "Bash", {"command": f"rm -rf {P}"}, outside, {}),
    ("Bash rm -rf home (holds the agent configs)", 2, "Bash", {"command": "rm -rf ~"}, outside, {}),
    ("Bash rm -rf everything in it (glob)", 2, "Bash", {"command": f"rm -rf {R}/*"}, outside, {}),
    ("Bash rm -r improve/ (holds a protected file)", 2, "Bash", {"command": "rm -r improve"}, R, {}),
    ("Bash rm -- a tool", 2, "Bash", {"command": f"rm -- {R}/tools/guard.py"}, outside, {}),
    ("Bash cd into the folder, then rm tools", 2, "Bash", {"command": f"cd {R} && rm -rf tools"}, outside, {}),
    ("Bash sudo rm -rf the folder", 2, "Bash", {"command": f"sudo rm -rf {R}"}, outside, {}),
    ("Bash bash -c with rm of the folder", 2, "Bash", {"command": f"bash -c 'rm -rf {R}'"}, outside, {}),
    ("Bash find the folder -delete", 2, "Bash", {"command": f"find {R} -name '*.tmp' -delete"}, outside, {}),
    ("Bash find -exec rm", 2, "Bash", {"command": f"find {R} -name '*.md' -exec rm {{}} +"}, outside, {}),
    ("Bash mv the folder away", 2, "Bash", {"command": f"mv {R} {outside}/moved"}, outside, {}),
    ("Bash mv out of private", 2, "Bash", {"command": "mv private/PRIVATE.md /tmp/"}, R, {}),
    ("Bash cp -r a backup over the folder root", 2, "Bash", {"command": f"cp -r {outside}/backup/. {R}"}, outside, {}),
    ("Bash rsync into the folder root", 2, "Bash", {"command": f"rsync -a {outside}/backup/ {R}/"}, outside, {}),
    # ordinary work inside the folder stays allowed
    ("Bash rm a scratch file in cache/working", 0, "Bash", {"command": f"rm {R}/cache/working/tmp.txt"}, outside, {}),
    ("Bash rm -r cache/working", 0, "Bash", {"command": "rm -r cache/working"}, R, {}),
    ("Bash find cache -delete", 0, "Bash", {"command": f"find {R}/cache -name '*.tmp' -delete"}, outside, {}),
    ("Bash edit a state card", 0, "Bash", {"command": f"sed -i 's/a/b/' {R}/projects/state/demo.md"}, outside, {}),
    # git
    ("Bash git checkout CORE.md", 2, "Bash", {"command": "git checkout -- CORE.md"}, R, {}),
    ("Bash git rm -r improve", 2, "Bash", {"command": "git rm -r improve"}, R, {}),
    ("Bash git clean in the folder", 2, "Bash", {"command": "git clean -fdx"}, R, {}),
    ("Bash git reset --hard in the folder", 2, "Bash", {"command": "git reset --hard"}, R, {}),
    ("Bash git log CORE.md", 0, "Bash", {"command": "git log --oneline -- CORE.md"}, R, {}),
    ("Bash git -C folder show CORE.md", 0, "Bash", {"command": f"git -C {R} show HEAD:CORE.md"}, R, {}),
    ("Bash git add and commit in the folder", 0, "Bash", {"command": "git add -A && git commit -m 'state card'"}, R, {}),
    # running the folder's own tools
    ("Bash run the checker", 0, "Bash", {"command": f"python3 {R}/tools/check_folder.py"}, outside, {}),
    ("Bash run the checker, relative path", 0, "Bash", {"command": "python3 tools/check_folder.py --root ."}, R, {}),
    ("Bash python3 -B runs a folder tool", 0, "Bash", {"command": f"python3 -B {R}/tools/check_folder.py"}, outside, {}),
    ("Bash run promote on a staged candidate", 0, "Bash",
     {"command": "python3 tools/promote.py cache/staging/x.md"}, R, {}),
    ("Write a candidate into cache/staging", 0, "Write", {"file_path": f"{R}/cache/staging/x.md"}, outside, {}),
    ("Edit memory/notes.md by hand (only promote.py writes memory)", 2, "Edit", {"file_path": f"{R}/memory/notes.md"}, outside, {}),
    ("Bash append to memory/INDEX.md", 2, "Bash", {"command": "echo '- M-9 · x' >> memory/INDEX.md"}, R, {}),
    ("Bash rm -r memory", 2, "Bash", {"command": f"rm -r {R}/memory"}, outside, {}),
    ("Bash read memory/notes.md", 0, "Bash", {"command": f"cat {R}/memory/notes.md"}, outside, {}),
    ("Write memory/_TEMPLATE.md", 2, "Write", {"file_path": f"{R}/memory/_TEMPLATE.md"}, outside, {}),
    ("Bash the guard self-test pipe from the setup steps", 0, "Bash",
     {"command": f"echo '{probe}' | python3 {R}/tools/guard.py; echo $?"}, outside, {}),
    ("Read CORE.md (not guarded)", 0, "Read", {"file_path": f"{R}/CORE.md"}, outside, {}),
    # quotes, keywords and nested commands are read the way the shell reads them
    ("Bash grep alternation in quotes reads CORE.md", 0, "Bash", {"command": 'grep -nE "FILL|OWNER" CORE.md'}, R, {}),
    ("Bash grep with ';' in the pattern", 0, "Bash", {"command": f'grep -n "a;b" {R}/tools/guard.py'}, outside, {}),
    ("Bash grep for a quoted '>'", 0, "Bash", {"command": 'grep -c "^>" README.md'}, R, {}),
    ("Bash 2>&1, run from inside tools/", 0, "Bash", {"command": "python3 -V 2>&1"}, f"{R}/tools", {}),
    ("Bash awk with '>' in its program, from inside tools/", 0, "Bash", {"command": "awk '$2 > 5' guard.py"}, f"{R}/tools", {}),
    ("Bash chmod +x a scratch script, from inside tools/", 0, "Bash", {"command": "chmod +x ../cache/working/x.sh"}, f"{R}/tools", {}),
    ("Bash if grep; then echo", 0, "Bash", {"command": "if grep -q OWNER CORE.md; then echo found; fi"}, R, {}),
    ("Bash for loop that reads the tools", 0, "Bash", {"command": f'for f in {R}/tools/*.py; do wc -l "$f"; done'}, outside, {}),
    ("Bash a comment that names CORE.md", 0, "Bash", {"command": "# later: > CORE.md\nls"}, R, {}),
    ("Bash find -exec cat with an escaped ;", 0, "Bash", {"command": f"find {R}/tools -name '*.py' -exec cat {{}} \\;"}, outside, {}),
    ("Bash run a folder tool directly", 0, "Bash", {"command": f"{R}/tools/check_folder.py --root {R}"}, outside, {}),
    ("Bash sort reads CORE.md", 0, "Bash", {"command": f"diff <(sort {R}/CORE.md) <(sort {outside}/core.md)"}, outside, {}),
    ("Bash sort -o into CORE.md", 2, "Bash", {"command": f"sort -o {R}/CORE.md {outside}/a"}, outside, {}),
    ("Bash eval with a redirect into CORE.md", 2, "Bash", {"command": 'eval "echo x > CORE.md"'}, R, {}),
    ("Bash ksh -c writing CORE.md", 2, "Bash", {"command": f"ksh -c 'echo x > {R}/CORE.md'"}, outside, {}),
    ("Bash bash -lc with sed -i", 2, "Bash", {"command": f"bash -lc \"sed -i 's/a/b/' {R}/CORE.md\""}, outside, {}),
    ("Bash cp inside $( )", 2, "Bash", {"command": f'echo "$(cp {outside}/a {R}/CORE.md)"'}, outside, {}),
    ("Bash rm inside backticks", 2, "Bash", {"command": f"echo `rm {R}/tools/guard.py`"}, outside, {}),
    ("Bash cp inside an if block", 2, "Bash", {"command": f"if true; then cp {outside}/a {R}/CORE.md; fi"}, outside, {}),
    ("Bash find -exec rm with an escaped ;", 2, "Bash", {"command": f"find {R} -name '*.md' -exec rm {{}} \\;"}, outside, {}),
    ("Bash 2> into CORE.md", 2, "Bash", {"command": "ls 2>CORE.md"}, R, {}),
    ("Bash &> into hooks/", 2, "Bash", {"command": f"ls &> {R}/hooks/x.txt"}, outside, {}),
    ("Malformed input -> allowed with a warning", 0, None, None, outside, {}),
]

events = os.path.join(R, "improve", "EVENTS.jsonl")
before = sum(1 for _ in open(events)) if os.path.exists(events) else 0
failures = 0
for name, want, tool, tin, cwd, env_extra in CASES:
    payload = "not json" if tool is None else json.dumps({"tool_name": tool, "tool_input": tin, "cwd": cwd,
                                                           "hook_event_name": "PreToolUse"})
    env = {k: v for k, v in os.environ.items() if k not in ("RULES_UNLOCK", "RULES_DIR")}
    env.update({"HOME": fake_home, **env_extra})
    p = subprocess.run([sys.executable, "-I", "-B", guard], input=payload, capture_output=True, text=True, env=env)
    ok = p.returncode == want
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} exit {p.returncode} (want {want})  {name}" + ("" if ok else f"  stderr: {p.stderr.strip()[:200]}"))
after = [json.loads(line) for line in open(events)][before:]
denies = sum(1 for e in after if e["action"] == "deny")
unlocked = sum(1 for e in after if e["action"] == "allow_unlocked")
want_denies = sum(1 for c in CASES if c[1] == 2)
print(f"\nevents logged: {denies} deny (want {want_denies}), {unlocked} allow_unlocked (want 1); keys {sorted(after[0]) if after else []}")
failures += (denies != want_denies) + (unlocked != 1)
p = subprocess.run([sys.executable, "-I", "-B", guard], input=probe, capture_output=True, text=True,
                   env={**{k: v for k, v in os.environ.items() if k not in ("RULES_UNLOCK", "RULES_DIR")}, "HOME": fake_home})
print("sample block message:", p.stderr.strip())
print(f"\n{len(CASES)} cases, {failures} failure(s)")
sys.exit(1 if failures else 0)
