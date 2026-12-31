# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project overview

**Dvir Token Manager** ("מנהל הטוקנים | DN") - a bilingual (Hebrew/English) local dashboard for tracking Claude Code token usage, costs, and session history. Reads the JSONL transcripts Claude Code writes to `~/.claude/projects/` and turns them into per-prompt cost analytics, tool/file heatmaps, subagent attribution, cache analytics, project comparisons, and a rule-based tips engine.

Adapted from a permissively-licensed upstream codebase. The UI, language, and brand are fully owned by Dvir Naaman; the underlying engine is MIT (see `LICENSE`).

## Status

Working codebase. 110 Python unit tests (`python -m unittest discover tests`). Seven UI tabs wired up: סקירה כללית, פרומפטים, שיחות, פרויקטים, מיומנויות, טיפים לחיסכון, הגדרות. Runs on Windows, macOS, and Linux.

Last full review and refresh pass: **2026-12-31** (1.2.1, bilingual). See `CHANGELOG.md`.

## Invariants worth knowing before editing

- **`pricing.json` is the only place rates live.** Do not hardcode a per-token price anywhere else; `tips.py` used to, and the numbers went stale without anything failing. Model ids go through `pricing.normalize_model` first, which strips a `[1m]`-style context suffix and a `-YYYYMMDD` snapshot suffix so both price as the base model.
- **The SSE stream fans out.** `server.publish()` writes to one bounded queue per connected client. Do not go back to a single shared queue: `queue.get()` pops, so one shared queue starves every tab but one, silently.
- **`turns` counts user messages, not sessions.** The Hebrew label is "פניות"; "שיחות" is reserved for `sessions`.
- **One response is several JSONL lines.** They share a `message.id` and repeat the same usage, but each carries a different content block. Count usage once and keep every block (`scanner._absorb_prior_lines`).
- **Never clear `messages` in a migration.** Claude Code deletes old transcripts, so the database may hold the only copy. Clear `files` to force a replay.
- **Rates can depend on the message**, not only the model (fast mode, long prompts). Price through `model_buckets` + `costs_by_model`.
- **The CLI writes UTF-8 deliberately.** Anything reading its output through a pipe must decode UTF-8 explicitly, or a Hebrew Windows locale decodes with cp1255 and the output is lost.

## Architecture

- `cli.py` → `token_dashboard/scanner.py` → `~/.claude/token-dashboard.db` (SQLite)
- `token_dashboard/server.py` exposes JSON APIs (`/api/*`) + SSE stream (`/api/stream`) + static frontend (`web/`)
- `web/` is vanilla JS, no build step - hash router + ECharts (vendored at `web/echarts.min.js`)
- `web/assets/brand/` - DN logo and favicon
- `web/assets/fonts/` - self-hosted Heebo (hebrew + latin + latin-ext)

## Conventions

- **Fully local.** Zero outbound calls. ECharts vendored, Heebo self-hosted, no Google Fonts CDN at runtime, no analytics.
- **Stdlib only.** No `pip install`. If a feature truly needs a third-party library, raise it before adding.
- **RTL-first CSS.** Use logical properties (`margin-inline-start`, `border-block-end`, `text-align: start`) - not physical (`margin-left`, `border-bottom`, `text-align: left`).
- **No visible text in code.** Every string is a key in `web/locales/{he,en}.json`, read by both `web/i18n.js` and `token_dashboard/i18n.py`. Call `t()` at render time, never at module load, or the toggle leaves stale text. `tests/test_i18n.py` enforces parity and scans the code for Hebrew.
- **English is the default everywhere.** Do not detect the browser or system language. Only a saved choice, `?lang=`, `--lang` or `TOKEN_MANAGER_LANG` changes it.
- **Layout direction comes from `dir` on `<html>`**, set by `web/i18n.js`. Do not set `direction` on `body`.
- **SQLite parameter binding always.** Any f-string in a SQL statement must interpolate only internal, caller-controlled values. User-reachable values go through `?`.
- **Brand tokens centralised** at the top of `web/style.css` (`:root` block). Re-use `var(--c-*)` rather than hardcoding hex.

## Customizing

Env vars: `TOKEN_MANAGER_LANG` (`en`/`he`), `PORT` (default 8080), `HOST` (default 127.0.0.1), `CLAUDE_PROJECTS_DIR`, `TOKEN_DASHBOARD_DB`. Pricing lives in `pricing.json`. See README.md.

## Verifying changes

```bash
python -m unittest discover tests          # all tests
python cli.py dashboard --no-open          # start the server
curl http://127.0.0.1:8080/api/overview    # sanity-check an endpoint
```

After any change: re-run the privacy grep documented in `PRIVACY_AUDIT.md` to confirm zero outbound URLs were introduced.
