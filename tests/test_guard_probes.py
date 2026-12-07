"""Extra probes for guard.py: compound commands, subshells, here-strings, process substitution, nested eval,
and quoted text that only looks like a pipe or a redirection.
Usage: python3 -I -B test_guard_probes.py <scaffolded folder>
Commands are only handed to the guard as text; nothing is executed. Exits 1 if any probe gives the wrong answer."""
import json
import os
import subprocess
import sys
import tempfile

R = os.path.realpath(sys.argv[1])
guard = os.path.join(R, "tools", "guard.py")
home = tempfile.mkdtemp(prefix="probe_home_")
out = os.path.join(home, "project")
os.makedirs(out)
RM = "r" + "m"
cases = [
    # (expected exit, command, cwd)
    (2, "{ echo x; } > CORE.md", R),
    (2, f"! cp {out}/a {R}/CORE.md", out),
    (2, "exec > CORE.md", R),
    (2, f"case y in y) cp {out}/a {R}/CORE.md;; esac", out),
    (2, f"while read l; do echo $l >> {R}/CORE.md; done < {out}/list", out),
    (2, f"(cd {R} && {RM} -rf tools)", out),
    (2, f"echo x | sudo tee {R}/CORE.md >/dev/null", out),
    (2, f"cat <<< 'x' > {R}/CORE.md", out),
    (2, f"echo x >| {R}/CORE.md", out),
    (2, f"echo x 2>>{R}/hooks/after_compaction.txt", out),
    (2, f"diff <(cat {out}/a) {out}/b && cp {out}/a {R}/tools/x.py", out),
    (2, f"tee >(cat > {R}/CORE.md) < {out}/a", out),
    (2, f"eval 'eval \"cp {out}/a {R}/CORE.md\"'", out),
    (0, 'git commit -m "fix: a > b; c | d"', R),
    (0, "echo 'use > to redirect'", R),
    (0, "printf '%s\\n' 'a|b' | grep -E 'a|b' CORE.md", R),
    (0, "jq '.tool_input | .file_path' settings.json", R),
    (0, 'python3 -c "import sys; print(1 > 0)"', R),
    (0, f"cat {R}/CORE.md | wc -l > {out}/n.txt 2>/dev/null", out),
    (0, f"grep -rn 'x' {R}/tools 2>&1 | head -5", out),
    (0, f"diff <(sort {R}/CORE.md) <(sort {out}/core.md)", out),
    (0, f"cat <<'EOF' > {out}/x.md\n> CORE.md and | and ;\nEOF", out),
    (0, "echo \"unterminated > CORE.md", R),  # an unclosed quote: the rest is one quoted word
    (0, "echo $((1 > 0))", R),
]
bad = 0
for want, cmd, cwd in cases:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd})
    env = {k: v for k, v in os.environ.items() if k not in ("RULES_DIR", "RULES_UNLOCK")}
    env["HOME"] = home
    p = subprocess.run([sys.executable, "-I", "-B", guard], input=payload, capture_output=True, text=True, env=env, timeout=20)
    ok = p.returncode == want
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} exit {p.returncode} want {want}  {cmd!r}  {p.stderr.strip()[:80]}")
print(f"{len(cases)} probes, {bad} unexpected")
sys.exit(1 if bad else 0)
