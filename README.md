# No BS AI free automations

Working AI automations you can copy, run, and change. Each one solves a single job. No funnel, no locked templates.

These are for engineers and builders who want to ship real automations, including people practicing Forward Deployed Engineer work or starting a small AI studio.

## Automations

| Folder | What it does |
| --- | --- |
| [01-inbound-lead-qualifier](automations/01-inbound-lead-qualifier/) | Scores a web form or webhook lead, writes the result to Google Sheets, and alerts Slack. |
| [02-meeting-notes-to-action-items](automations/02-meeting-notes-to-action-items/) | Turns transcript text into decisions, owners, and dates, then posts a Slack recap and emails a summary. |
| [03-support-inbox-triage](automations/03-support-inbox-triage/) | Reads a Gmail message, labels and prioritizes it, and saves a draft reply. It never sends. |
| [04-ask-your-docs](automations/04-ask-your-docs/) | Answers questions from a folder of markdown and text files through a small chat endpoint. |
| [05-weekly-kpi-digest](automations/05-weekly-kpi-digest/) | Reads KPI rows from Google Sheets every Monday, writes a short plain-English summary, and posts it to Slack. |

## How to use this repo

1. Pick one folder. Read that README first.
2. Copy `.env.example` to `.env` if you want to run the Python version.
3. For n8n: open the workflow JSON, import it into self-hosted or cloud n8n, then attach your own credentials. Placeholder IDs in the JSON are meant to be replaced.
4. Run the sample data before you point it at live traffic.
5. Change the prompt, the sheet columns, and the Slack channel so it matches your work.

Python versions use the standard library only. From the repo root:

```bash
python3 automations/01-inbound-lead-qualifier/qualify.py
python3 automations/04-ask-your-docs/ask.py "How do I reset a workspace password?"
```

Set `OPENAI_API_KEY` for live model calls. Add `--mock` to run a sample without a key. Tests mock the model, so they run without a key:

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

## Folder naming

Each automation lives in `automations/NN-short-name/`. The number is the order it was added. New automations take the next number. That keeps a weekly cadence easy to follow: `06-...`, `07-...`, and so on.

## What this repo will not do

It will not send support replies on its own. It will not hide credentials in workflow files. Sample names and companies are fictional.

## License

MIT. See [LICENSE](LICENSE).

Built by No BS AI. Take what helps. [nobsaihq.substack.com](https://nobsaihq.substack.com)
