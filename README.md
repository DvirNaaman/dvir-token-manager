# Token Manager | DN

**See where your Claude Code tokens and money go. Local, private, no install. In English and Hebrew.**

[עברית](#עברית) · [Tool page](https://dvirnaaman.co.il/dvir-lab/dvir-token-manager/) · [Changelog](CHANGELOG.md)

A local dashboard for analyzing Claude Code token usage. It reads the JSONL transcripts Claude Code stores under `~/.claude/projects/` and turns them into cost views, conversation history, top-spend prompt analysis, tool-usage heatmaps, cache analytics, cross-project comparisons, and skill usage breakdowns.

![Overview: sessions, tokens, cache and estimated cost over the last 30 days](docs/images/overview-en.png)

![Savings tips based on the last seven days](docs/images/tips-en.png)

*Screenshots show generated demo data.*

## What you get

- **Overview:** sessions, prompts, tokens and estimated cost for the last 7, 30 or 90 days, or all time.
- **Prompts:** which prompts used the most tokens, and what each one triggered.
- **Sessions and projects:** every session record by record, and projects side by side.
- **Skills:** which skills run most, and how much context each one loads.
- **Savings tips:** files read again and again, a low cache hit rate, short answers that did not need Opus.
- **Current prices:** Opus, Sonnet, Haiku and Fable, including fast mode and long prompts.

## Language

Click the flag in the top bar to switch between English and Hebrew. The layout, charts and tips switch with it, and your choice is remembered. On the first visit the dashboard follows your browser language.

The terminal commands follow your system language. To choose one, add `--lang en` or `--lang he`, or set `TOKEN_MANAGER_LANG`.

Want another language? Every string is in one file, `web/locales/en.json`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Fully private

The tool runs entirely on your machine. No telemetry, no outbound network calls, no third-party requests. The server listens on `127.0.0.1:8080` only. All assets (ECharts, Heebo, icons) are served locally from the `web/` directory.

For independent verification, see `PRIVACY_AUDIT.md` in the project directory.

## Requirements

- Python 3.9 or newer
- Claude Code installed with at least one existing conversation under `~/.claude/projects/`
- A modern browser (Chrome, Edge, Firefox)
- No `pip install` required. The tool uses the Python standard library only.

## Running

```bash
git clone https://github.com/DvirNaaman/dvir-token-manager.git
cd dvir-token-manager
python cli.py dashboard
```

The command starts the server at `http://127.0.0.1:8080` and opens it automatically in your browser. The server re-scans every 30 seconds and pushes live updates over SSE, so you don't need to refresh manually. The first start reads your whole history and can take a minute or so.

To stop: `Ctrl+C`.

## Additional CLI commands

```bash
python cli.py scan      # manually scan for new JSONL files
python cli.py today     # today's summary in the terminal
python cli.py stats     # all-time summary in the terminal
python cli.py tips      # savings tips based on usage patterns
```

Any command accepts `--db PATH`, `--projects-dir PATH` and `--lang en|he`, written after the command name.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `HOST` | `127.0.0.1` | Server listen address |
| `PORT` | `8080` | Server listen port |
| `CLAUDE_PROJECTS_DIR` | `~/.claude/projects` | Source of JSONL files |
| `TOKEN_DASHBOARD_DB` | `~/.claude/token-dashboard.db` | Location of the local SQLite database |
| `TOKEN_MANAGER_LANG` | system language | Language of the terminal commands, `en` or `he` |

## Privacy blur shortcut

Pressing `Ctrl + B` anywhere in the dashboard blurs prompt text and sensitive content, useful for screenshots. Press again to unblur.

## How to verify zero outbound calls

macOS / Linux:

```bash
grep -rEi "https?://" --include="*.py" --include="*.js" --include="*.html" --include="*.css" . \
  | cut -c1-200 | grep -vE "127\.0\.0\.1|localhost"
```

Windows (PowerShell):

```powershell
Get-ChildItem -Recurse -Include *.py,*.js,*.html,*.css |
  Select-String -Pattern 'https?://(?!127\.0\.0\.1|localhost)'
```

The output should be empty aside from the local URL built in `cli.py`, comments in ECharts LICENSE headers and the upstream attribution links listed in `PRIVACY_AUDIT.md`.

## Credits and license

- **Original engine:** [Nate Herk](https://github.com/nateherkai) - author of the original JSONL analyzer and dashboard code, released under the MIT license.
- **This version:** [Dvir Naaman](https://github.com/DvirNaaman) - full UI rewrite, English and Hebrew interface, current pricing including fast mode and long prompts, corrected token and tool counts, tips engine, and design.

The project as a whole is distributed under the MIT license (see the `LICENSE` file). You're welcome to use, modify, and distribute it - just preserve both copyright lines in the license file.

## Troubleshooting

**Hebrew text shows as mojibake in the terminal on Windows:** run `chcp 65001` once in the CMD window before the command, or use PowerShell / Windows Terminal which support UTF-8 by default.

**Dashboard is empty:** make sure at least one conversation exists under `~/.claude/projects/<slug>/<session>.jsonl`. In non-standard environments, point to it manually with `--projects-dir`.

**Port in use:** run with a different port.

- macOS / Linux: `PORT=8090 python cli.py dashboard`
- Windows (PowerShell): `$env:PORT=8090; python cli.py dashboard`
- Windows (CMD): `set PORT=8090 && python cli.py dashboard`

## What's new in 1.2.0

- The whole tool in English and Hebrew: dashboard, charts, tips and terminal.
- One click on the flag switches the language and the layout direction.
- The top bar fits narrow windows and phones.

Full list: [CHANGELOG.md](CHANGELOG.md).

## Pricing

Rates live in `pricing.json`, together with the date they were last checked against Anthropic's list prices. The tool never goes online, so new prices arrive with a new version, or you can edit the file and restart. A model missing from the file is priced by its family (Opus, Sonnet, Haiku, Fable), and the overview marks the total as including an estimate.

Costs are what the same usage would cost on the API. They do not include the 1.1x surcharge for US-only inference.

## עברית

<div dir="rtl">

**מנהל הטוקנים** מראה לאן הולכים הטוקנים והכסף שלכם ב-Claude Code. הכלי רץ כולו על המחשב שלכם ולא שולח שום מידע החוצה.

הממשק זמין בעברית ובאנגלית. לחיצה על הדגל בסרגל העליון מחליפה את השפה ואת כיוון הדף, והבחירה נשמרת.

כדי להתחיל צריך Python 3.9 ומעלה. מריצים את שלוש הפקודות שבסעיף [Running](#running), ולוח הבקרה נפתח בדפדפן.

הסבר מלא בעברית: [דף הכלי באתר](https://dvirnaaman.co.il/dvir-lab/dvir-token-manager/)

![סקירה כללית בעברית](docs/images/overview-he.png)

</div>
