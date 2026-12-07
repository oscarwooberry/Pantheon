"""Tests for scaffold.py: refusals, a folder that already holds files, the second run, the display
path under HOME, and the wiring advice when a tool's instruction file already exists (simulated;
no real file is created or read).
Usage: python3 -I -B test_scaffold.py <skill folder> <scratch dir>"""
import importlib.util
import os
import stat
import subprocess
import sys

skill, work = sys.argv[1], sys.argv[2]
script = os.path.join(skill, "scripts", "scaffold.py")
failures = []


def expect(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  -> {str(detail)[:600]}"))
    if not ok:
        failures.append(name)


def run(*args, home):
    p = subprocess.run([sys.executable, "-I", "-B", script, *args], capture_output=True, text=True,
                       env={**os.environ, "HOME": home}, stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout + p.stderr


home = os.path.join(work, "home")
os.makedirs(home, exist_ok=True)

# 1. refusals write nothing
code, out = run("--target", home, home=home)
expect("refuses HOME itself as the target", code != 0 and "folder of its own" in out, out)
code, out = run("--target", os.path.join(work, "x"), "--tools", "vim", home=home)
expect("unknown tool -> error", code != 0 and "unknown tool" in out, out)
code, out = run("--target", os.path.join(work, "x"), "--with", "nope", home=home)
expect("unknown optional part -> error", code != 0 and "unknown optional part" in out, out)
expect("refused runs created nothing", not os.path.exists(os.path.join(work, "x")))
code, out = run("--target", os.path.join(work, "x"), "--blueprint", os.path.join(work, "missing.md"), home=home)
expect("missing blueprint -> clear error, nothing created",
       code != 0 and "blueprint not found" in out and not os.path.exists(os.path.join(work, "x")), out)
code, out = run("--target", os.path.join(work, "none_parts"), "--with", "none", "--dry-run", home=home)
expect("--with none -> accepted as no optional part", code == 0 and "Would create" in out, out)

# 2. a target that already holds its own CORE.md and a private/ folder others can read
t = os.path.join(work, "existing")
os.makedirs(os.path.join(t, "private"), exist_ok=True)
os.chmod(os.path.join(t, "private"), 0o755)
with open(os.path.join(t, "CORE.md"), "w") as f:
    f.write("my own core\n")
code, out = run("--target", t, "--owner", "Sam", home=home)
expect("existing CORE.md kept byte for byte", open(os.path.join(t, "CORE.md")).read() == "my own core\n", out)
expect("existing CORE.md listed as kept", "= CORE.md (exists; left unchanged)" in out, out)
expect("loose existing private/ -> advice printed, mode left alone",
       "the owner should run: chmod 700" in out and stat.S_IMODE(os.stat(os.path.join(t, "private")).st_mode) == 0o755, out)
expect("default --tools -> Claude Code advice only",
       "Claude Code:" in out and "Codex CLI" not in out and "Gemini CLI" not in out and "Cursor:" not in out, out)
expect("no optional parts -> general router advice", "Add a router row to CORE.md for every topic file" in out, out)
expect("hooks run the brief with --promote at start-up and after compaction",
       'session_brief.py --promote"' in out and 'session_brief.py --promote --event compact"' in out, out)
expect("the check comes before the hooks, and the hooks say they run in every project",
       out.index("4. Check:") < out.index("5. Optional Claude Code hooks") and "run in every project" in out, out)
expect("next steps include the promotion dry run", "promote.py --dry-run must say there are no candidates yet" in out, out)
expect("memory/_TEMPLATE.md and memory/notes.md created",
       os.path.isfile(os.path.join(t, "memory", "_TEMPLATE.md")) and os.path.isfile(os.path.join(t, "memory", "notes.md")))
expect("owner name filled into README.md", "Sam's knowledge folder" in open(os.path.join(t, "README.md")).read())
code, out = run("--target", t, "--owner", "Sam", home=home)
expect("second run creates nothing", "Created 0 file(s) and 0 folder(s)" in out, out)

# 3. a target under HOME is shown as ~/...
t2 = os.path.join(home, "kf")
code, out = run("--target", t2, home=home)
expect("target under HOME -> import line @~/kf/CORE.md", "the line @~/kf/CORE.md" in out, out)
expect("CORE.md names its folder as ~/kf", "`~/kf`" in open(os.path.join(t2, "CORE.md")).read())

# 4. wiring advice when each tool's instruction file already exists (existence simulated)
spec = importlib.util.spec_from_file_location("scaffold_under_test", script)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.os.path.lexists = lambda p: True
lines = mod.adapter_lines(["claude", "codex", "gemini", "cursor"], "~/kf/CORE.md", "/abs/kf/CORE.md")
expect("Claude file exists -> add the line, keep the rest", "keep the rest" in lines[0], lines)
expect("Codex file exists -> pointer line on top, keep the rest, no symlink, no mkdir",
       "keep the rest" in lines[1] and "ln -s" not in lines[1] and "mkdir" not in lines[1], lines)
expect("Gemini file exists -> keep the rest; pointer, not symlink",
       "keep the rest" in lines[2] and "not a symlink" in lines[2], lines)
expect("Cursor -> pointer sentence with the absolute path", "/abs/kf/CORE.md" in lines[3], lines)

print(f"\n{len(failures)} failed expectation(s)")
sys.exit(1 if failures else 0)
