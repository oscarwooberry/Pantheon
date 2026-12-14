---
name: pantheon
description: Pantheon sets up, extends and maintains a knowledge folder - one folder of standing rules, live project state cards and append-only records that every AI coding agent (Claude Code, Codex CLI, Gemini CLI, Cursor) loads, so sessions share one memory that grows by itself through checked promotion, follow the owner's approval and privacy rules, and pick up where the last session stopped. Use this skill whenever the user wants to create or organize a rules folder for their agents, a global CLAUDE.md or AGENTS.md setup, memory shared across sessions or agents, promoting findings or lessons into memory, project state or hand-off notes, rule-change proposals, or start-up briefs and guard hooks for their agents, even if they never say "Pantheon" or "knowledge folder".
---

# Pantheon

Pantheon builds and maintains a knowledge folder: one directory (default `~/rules`) that every agent loads at the start of a session. A small `CORE.md` holds the owner's universal rules and a router (task → file to read first); topic files hold detail; one state card per project holds the live state; records are append-only; what sessions learn is staged in `cache/staging/` and promoted into memory by a script once it passes its checks; rule changes go through proposals the owner approves; optional hooks run the promotion and print a start-up brief at every session start, and guard the protected files.

`references/BLUEPRINT.md` is the full design: the layout, what every file is for and its format, the templates, four small tool scripts, and (Appendix C) the scaffold script again, for setups without the skill. Read its sections 1 to 5 before setting up a folder, and the other sections when the task needs them: 6 wiring, 7 hooks, 8 rule changes, 9 several sessions or machines, 10 setup steps, 11 upkeep.

## Ground rules while using this skill
- The folder holds the owner's own rules and knowledge, so never invent content for them. Ask, or leave the `<FILL: …>` blank in place and list it in your report. Bullets tagged `[starter]` are suggestions the owner keeps, edits or deletes. Other `<…>` tokens, such as `<UTC>`, are formats, not blanks; in a `_TEMPLATE.md` file, every `<…>` is filled in when the template is copied.
- Never replace or overwrite a file that existed before you started; `scripts/scaffold.py` refuses to. The new templates are meant to be filled in place.
- Changing an agent tool's own configuration (`~/.claude/CLAUDE.md`, `~/.claude/settings.json`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`, Cursor's rules) changes every future session. Show the owner the exact lines and wait for their yes before writing them. Merge into existing files; never replace one.
- If the folder's guard hook is already active and blocks a change the owner approved, don't route around it: give the owner the exact change to make, or ask them to start a session with `RULES_UNLOCK=1`.
- Keep secrets out of every file: `private/access.md` says where a credential lives, never the credential.

## A. Set up a new folder
1. Ask once, in one message, only about what the request has not settled, with a default for each:
   - where to put it (default `~/rules`; not inside a cloud-synced folder such as iCloud Desktop & Documents, Dropbox or OneDrive);
   - which agent tools the owner uses (default: Claude Code only);
   - the name agents should call the owner;
   - optional parts (default: none): `research` (four research ledgers), `papers` (one digest of settled decisions per deliverable), `coverage` (a map for migrating older instruction files; default yes when `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` or `~/.gemini/GEMINI.md` already exists);
   - Optional hooks for the selected agents. Codex supports startup and post-compaction promotion; Antigravity supports conversation startup; Gemini CLI and Cursor support startup and pre-compaction promotion. Claude Code hooks (default: yes). Say that they go in `~/.claude/settings.json` and so run in every project: at each session start they promote checked candidates into memory and add a brief of at most 2 KB to the context, and the guard blocks agent edits to the folder's protected files and to the agent tools' configuration files.
2. Preview, then create:
   `python3 <this skill's folder>/scripts/scaffold.py --target <dir> --owner "<name>" [--with <parts>] --tools <claude,codex,gemini,antigravity,cursor> --dry-run`
   Leave out `--with` when no optional part is wanted. Show the owner the list. If the target folder is new or empty, run the same command without `--dry-run`; if it already holds files, wait for the owner's yes first. The script never overwrites a file, makes `private/` owner-only, and prints the blanks per file and the next steps with the owner's paths filled in.
3. Fill `CORE.md` with the owner, one blank at a time:
   - §1: how to address them, language, tone;
   - §2: the actions that need their typed OK;
   - §3: commit identity and attribution policy;
   - §5: their agent tools' configuration files, and the same list in `EXTRA_PROTECTED` in `tools/guard.py`;
   - §6: one router row per topic file and per optional part (the scaffold printed the exact rows).
   Privacy categories belong in `private/PRIVATE.md`, not in `CORE.md`. Keep `CORE.md` under about 5 KB (the checker warns above 5.5 KB). The starter text already uses about 4.5 KB, so cut starter rules the owner doesn't want before adding new ones, and put detail in topic files.
4. Topic files: keep the three starters, trimmed to the rules the owner agrees with, and fill their blanks. Add a topic file only where the owner already has rules: copy `topics/_TEMPLATE.md` and add a router row.
5. State cards: one per active project, made from `projects/state/_TEMPLATE.md` and named after the project's folder or repository in lowercase with hyphens (for example `projects/state/my-app.md`), plus a line in `projects/INDEX.md`. Background that rarely changes (what the project is, where its files live) goes beside the card in `projects/state/<name>.context.md`, not in it, and each waiting item carries the date it was asked. With no active project, skip this; the first session on a project creates its card.
6. Ask the owner to fill `private/PRIVATE.md`, `private/access.md` and `private/scan_terms.txt` themselves; don't ask them to paste private items into the chat.
7. Wire the tools the owner uses (blueprint section 6). Show the exact lines first and wait for the owner's yes:
   - If a tool's instruction file already exists, keep it: add the adapter line at its top and leave the rest (for Codex, the pointer line instead of the symlink). Then move its rules into the folder, recording where each landed in `COVERAGE.md` (keep the stricter rule where two conflict); delete a moved line from the old file only with the owner's yes.
   - Give agents write access to the folder from any project (Claude Code: `permissions.additionalDirectories`).
   - Fill the Wiring section of `README.md`.
   - Wire the hooks last, if wanted (section 7), and only after `python3 <dir>/tools/check_folder.py` reports `0 fail`: they may take effect at once, after which fixing a protected file needs the owner's unlock. Check that `python3 --version` works, then merge each printed JSON configuration into its labeled file, keeping existing entries. Review the Codex definitions in Settings > Hooks or `/hooks`.
8. Verify, and report each result:
   - `python3 <dir>/tools/check_folder.py`: its last line must start with `0 fail`. Each remaining WARN names a blank or a step still open.
   - `python3 <dir>/tools/session_brief.py` prints the brief, and `python3 <dir>/tools/promote.py --dry-run` says there are no candidates yet.
   - Guard, if wired: pipe a fake call into it rather than really editing `CORE.md`, because hooks load when a session starts and the current session may not be guarded yet. Run the `echo '{"tool_name":"Edit",...}' | python3 <dir>/tools/guard.py; echo $?` line the scaffold printed; it must print the block message and `2`.
   - Ask the owner to open a new session and ask the agent which file it would read first before a commit; the answer should come from the router.
9. Offer `git init` in the folder for a local history: commits as the owner, never pushed to a public host. The `.gitignore` already keeps `private/`, `cache/` and `archive/` out.

## B. Add to an existing folder
- A new rule area: copy `topics/_TEMPLATE.md` to `topics/<area>.md` and add a router row to `CORE.md`. `CORE.md` is protected, so the row needs the owner's OK.
- A new project: a state card from the template, a line in `projects/INDEX.md`, and a `<name>.context.md` beside the card if the project has background worth keeping.
- Something learned is worth keeping (a checked result, a dead end, a tool trap): copy `memory/_TEMPLATE.md` to `cache/staging/<short-name>.md` and fill it in; where its kind needs a checker, a different session checks it (a finding no one can check yet may be staged with `status: unverified`; it enters marked UNVERIFIED and is recounted from its evidence before anyone quotes it). The hook promotes it at the next session start, or run `python3 <dir>/tools/promote.py`. Never write to `memory/` by hand.
- A rule failed or two rules conflict: append a proposal block (format in `improve/README.md`) and tell the owner in one line.
- Migrating older instruction files: record each source in `COVERAGE.md` (where it landed, and any conflict). Keep the stricter rule until the owner decides.
- An optional part added later: run the scaffold again with `--with <part>`; it creates only the missing files.

## C. Maintain
- Run `tools/check_folder.py`; fix every FAIL and report the WARNs.
- Move closed state-card lines to `projects/state/archive/<project>.md` (append-only). Waiting items asked more than 7 days ago (the brief counts them; the checker lists them and any without a date): re-ask the owner once, then close or re-date each.
- Candidates still waiting in `cache/staging/`: `python3 <dir>/tools/promote.py --dry-run` says why; fix them or move them out. A memory entry is never edited or deleted; a correction is a new candidate with `supersedes: <ID>`. With the research part, read `memory/research/INDEX.md` before the ledgers; if the brief says it is out of date, run `python3 <dir>/tools/promote.py --reindex`.
- Review open proposals in one batch: merge duplicates, prefer a code check to more prose, and suggest deletions so `CORE.md` stays small. Applying any rule change needs the owner's typed OK (`improve/README.md`, section 4).

## Report back
End with the files created or changed (full paths), the blanks still open, the decisions waiting for the owner, and the last lines of `check_folder.py`'s output.
