# Weekly KPI digest

Reads KPI rows, writes a short plain-English summary, and posts it to Slack every Monday.

**Who it's for:** operators who already keep numbers in a sheet and want a Monday note without rewriting it by hand.

## Flow

```
Monday 09:00 (or Manual Test)
        |
        v
  Read Google Sheet "KPIs"
        |
        v
  LLM writes headline, wins, watchouts
        |
        v
  Slack post
```

## Setup (under 10 minutes)

1. Import `workflow.json` into n8n.
2. Attach Google Sheets, OpenAI, and Slack credentials.
3. Create a sheet named `KPIs` with columns `week,metric,value,previous_value,unit`. Sample rows are in `samples/kpis.csv`.
4. Paste the sheet ID over `YOUR_GOOGLE_SHEET_ID`.
5. Set the Slack channel. Default is `#automations`.
6. Run **Manual Test**, then activate the Monday schedule. The hour uses your n8n instance timezone.

Python alternative, using the sample CSV:

```bash
export OPENAI_API_KEY=your-openai-api-key
python3 automations/05-weekly-kpi-digest/digest.py
```

## Credentials

| Placeholder | Used for |
| --- | --- |
| Google Sheets OAuth | Reading KPI rows |
| OpenAI credential / `OPENAI_API_KEY` | Writing the digest |
| Slack API | Posting the digest |
| `YOUR_GOOGLE_SHEET_ID` | Source sheet |

## How to test

1. Load `samples/kpis.csv` into the sheet, or run the Python script on that file.
2. Confirm the digest mentions lead volume, reply time, and ticket count from the sample.
3. Confirm Slack gets one message, not one message per row.

## Cost notes

One model call per week, plus one Sheets read. This is one of the cheapest automations in the repo.

## Make it yours

- Add a week filter so the sheet can keep history.
- Post to email as well as Slack.
- Flag any metric that moved more than 20 percent.
- Change Monday 09:00 to whatever morning your team actually reads Slack.
