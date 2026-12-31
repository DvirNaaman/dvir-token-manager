# Changelog

## 1.2.1 - 2026-12-31

### Changed
- **English is always the default**, in the dashboard and in the terminal, whatever the browser or system language is. The flag switches to Hebrew and the choice is remembered. For Hebrew in the terminal, use `--lang he` or `TOKEN_MANAGER_LANG=he`.

### Fixed
- `stats` and `today` print 0 instead of None on an empty database.

## 1.2.0 - 2026-12-31

### Added
- **English interface.** A flag in the top bar, and in the first-run dialog, switches between English and Hebrew. Layout direction, charts and tips switch with it, and the choice is remembered. The first visit follows the browser language.
- **English terminal output.** It follows the system language. `--lang en|he` or `TOKEN_MANAGER_LANG` sets it explicitly.
- All strings live in `web/locales/`, one file per language.

### Fixed
- The top bar no longer runs off the screen in narrow windows.
- A burst of requests from the browser could be refused on Windows, leaving a chart or an icon missing.
- The README asked for Python 3.8. The tool needs 3.9.

### Upgrading
Hebrew browsers and Hebrew systems keep Hebrew. Nothing changes in the data.

## 1.1.0 - 2026-12-28

Costs and counts change after this update. The new numbers are the correct ones.

### Fixed
- **Prices for the current models.** Opus 5.5 and 5.6, Sonnet 5.5 and 5.6, Haiku 5.5 and Fable / Mythos 5.1 and 5.2 were missing, so they were priced as their older siblings. Sonnet 5 is corrected to $2 / $10.
- **Every tool call is counted.** Claude Code writes one response as several lines, one content block each. Only the last line was kept, which dropped tool calls whenever a response made more than one.
- **Prompts are matched to their answers** when Claude Code writes attachment records in between.
- **The prompt count counts prompts.** Tool results are stored as "user" records too and used to be included.
- **The first scan is much faster.** A missing index made every line a full table scan.

### Added
- Haiku 5.5 long-prompt pricing (above 100,000 tokens), decided per message.
- Fast mode pricing.
- The overview says so when a cost includes models that are not in the price list, and the settings tab shows when prices were last checked.

### Upgrading
The first start after the update re-reads the transcripts that are still on disk. History from transcripts Claude Code has already deleted is kept as it was.

### Also in this release (pushed on 2026-08-13)
- Corrected Opus prices, and support for model ids with a `[1m]` or date suffix.
- Several dashboard tabs can be open at once.
- Requests with a non-loopback `Host` header are rejected, and static file serving is stricter.
- The prompts tab respects the date range, and project listings are faster.
- Hebrew CLI output survives a pipe on Windows.

## 1.0.0 - 2026-05-18

First public release.
