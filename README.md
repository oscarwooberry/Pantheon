# Pantheon

One folder of rules, live project state and records that every AI coding agent you use loads at the start of a session.

AI agents forget everything between sessions, and each tool keeps its own instruction file. Pantheon sets up a **knowledge folder** (default `~/rules`) that fixes both. Claude Code, Codex, Antigravity, Gemini CLI and Cursor all load the same small `CORE.md`. It routes them to the rules for each kind of task and to a live state card for each project, so a new session, or a different agent, carries on where the last one stopped.

Pantheon ships only the structure. Every rule in it is a starting point for you to replace with your own.

## What you get

- **A small core with a router.** `CORE.md` stays under about 5 KB and is always loaded. It ends with a table that maps each kind of task to the file to read first. Detail lives in topic files that agents read only when a task needs them.
- **Live state cards.** Each project gets one card, capped at 4 KB and 60 lines, that says what is running, what waits for you and what comes next.
  - Background that rarely changes goes in a separate `<project>.context.md` beside the card.
  - Each item waiting on you carries the date it was asked. After 7 days it is asked once more, then closed or re-dated.
- **Append-only records.** Proposals, the changelog, guard events, archives and decision logs are only ever appended to. A file that gets replaced is renamed `<name>.superseded_<UTC>`, never deleted.
- **Memory that updates itself.** Sessions stage what they learned in `cache/staging/`. `tools/promote.py` moves each candidate into `memory/` once it passes its checks.
  - A finding or a dead end must be checked by someone other than whoever built it. A finding that no one else can check yet may enter marked UNVERIFIED, with its evidence file; the next session to rely on it recounts it, and a checked entry then replaces it. Dead ends cannot skip the check.
  - A correction is a new entry that supersedes the old one; nothing in memory is edited by hand.
- **Rule changes you approve.** Agents append proposals when a rule fails or two rules conflict. A rule changes only after you type your OK, live, in the session that applies it.
- **Privacy by design.**
  - `private/` is readable by its owner only, and is never synced or committed.
  - You list your own private terms in `private/scan_terms.txt`; the checker fails if any of them turns up outside `private/`.
- **Optional hooks.**
  - **Session brief and memory promotion:** All five supported agents can promote ready candidates automatically once their startup hook is installed. Claude Code and Codex also promote after compaction. Gemini CLI and Cursor promote before compaction.
  - **Claude Code pre-tool guard:** blocks agent edits to protected files and to the agent tools' configuration. It reads shell commands the way the shell does, including what runs inside `sh -c`, `eval`, `$( )` and backticks.
- **A hygiene checker.** `tools/check_folder.py` checks size budgets, router paths, stale cards, waiting items with no date or past 7 days, blanks left to fill, the staging backlog and private terms.
- **Optional parts:**
  - `research`: four research ledgers, plus a generated index (one row per entry: status, project, date, `ledger:line`, title, tags) that agents read first; the brief says when it is out of date;
  - `papers`: one digest of settled decisions per deliverable;
  - `coverage`: a map for moving older instruction files into the folder.

Everything runs on Python 3 using only its standard library.

## What is in this repository

| Path | What it is |
|---|---|
| `pantheon/` | The Claude Code skill: `SKILL.md`, `scripts/scaffold.py`, and `references/BLUEPRINT.md` (the full design) |
| `pantheon.skill` | The same skill folder as a zip, ready to install |
| `PANTHEON_BLUEPRINT.md` | The standalone blueprint for any agent, or for setting up by hand. It is identical to `pantheon/references/BLUEPRINT.md` |
| `tests/` | The test suites, and `run_tests.sh`, which runs them all on a fresh folder |

The blueprint covers:
- the layout;
- what each file is for and its format;
- the templates;
- the four tool scripts (`session_brief.py`, `promote.py`, `guard.py`, `check_folder.py`);
- the scaffold script.

## Install

### With Claude Code (the skill)

```bash
git clone https://github.com/oscarwooberry/Pantheon.git pantheon-repo
mkdir -p ~/.claude/skills
cp -R pantheon-repo/pantheon ~/.claude/skills/
```

Then start Claude Code and ask it to "set up my knowledge folder". The skill does the rest:
1. It asks where to put the folder, which agent tools you use and which optional parts you want.
2. It previews the files, creates them and fills `CORE.md` with you.
3. It shows you every change to your agent tools' configuration and waits for your yes before writing it.

### With any other agent, or by hand (the blueprint)

Give `PANTHEON_BLUEPRINT.md` to your coding agent and say:

> Set up a knowledge folder at ~/rules from this blueprint. Follow its note for the agent, and ask me before you change any agent configuration.

To run the scaffold yourself, use the commands from the note at the top of the blueprint:

```bash
python3 pantheon/scripts/scaffold.py --target ~/rules --owner "<your name>" --dry-run
python3 pantheon/scripts/scaffold.py --target ~/rules --owner "<your name>"
```

Then follow blueprint section 10, "Setting it up, step by step". You can add these options:
- `--with research,papers,coverage` for the optional parts;
- `--tools claude,codex,gemini,antigravity,cursor` to get the wiring printed for each tool.

The scaffold prints the optional promotion hooks for the selected agents. Review and merge them into the indicated configuration files, and approve them in the agent if prompted. A fresh download contains the setup, and automatic promotion begins after that one-time configuration.

The scaffold never overwrites an existing file.

## Using it day to day

- **Start a session as usual.** The agent loads `CORE.md`, reads the files its router names for the task, and reads the project's state card.
- **Something worth keeping:** the agent stages it in `cache/staging/`. A configured promotion hook processes it at startup. In sessions without that hook, the agent runs `python3 ~/rules/tools/promote.py` after staging.
- **A rule that failed:** the agent appends a proposal and tells you in one line. You approve or reject it by typing in that session.
- **Changing a protected file:** start a maintenance session with `RULES_UNLOCK=1`, for example `RULES_UNLOCK=1 claude`.
- **Weekly:** run `python3 ~/rules/tools/check_folder.py` and fix what it reports.

Your knowledge folder holds your own rules and knowledge. Keep it local, or sync it only between your own machines (blueprint section 9). Never push it to a public host.

## Tests

```bash
bash tests/run_tests.sh
```

This builds a fresh folder in a temporary directory, then runs:
- the promotion tests;
- the guard tests, plus extra probes;
- the checker and brief tests;
- the scaffold tests.

It also checks that the two blueprint copies are identical. Everything happens in temporary directories, and the guard tests use a fake home folder, so your real home folder and agent settings are never touched.

## License

MIT. See `LICENSE`.
