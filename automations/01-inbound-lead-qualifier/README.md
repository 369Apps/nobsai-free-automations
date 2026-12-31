# Inbound lead qualifier

Scores a new inbound lead, writes the result to a sheet, and pings Slack so a human can follow up.

**Who it's for:** builders who get form fills or webhook leads and want a first pass before anyone spends time on a call.

## Flow

```
Web form / webhook
        |
        v
  Normalize fields
        |
        v
  LLM scores and summarizes
        |
        +--> Google Sheets row
        +--> Slack alert
```

## Setup (under 10 minutes)

1. Import `workflow.json` into n8n.
2. Create credentials for OpenAI, Google Sheets, and Slack. The JSON uses placeholder IDs (`REPLACE_OPENAI_CREDENTIAL_ID` and friends). Re-select your credentials on each node.
3. Create a Google Sheet with the headers in `samples/sheet-headers.csv`. Paste the sheet ID over `YOUR_GOOGLE_SHEET_ID`.
4. Set the Slack channel. The workflow defaults to `#automations`.
5. Activate the workflow and copy the webhook URL.

Python alternative, from the repo root:

```bash
export OPENAI_API_KEY=your-openai-api-key
python3 automations/01-inbound-lead-qualifier/qualify.py
```

## Credentials

| Placeholder | Used for |
| --- | --- |
| `OPENAI_API_KEY` / OpenAI credential | Scoring the lead |
| Google Sheets OAuth | Appending the row |
| Slack API | Posting the alert |
| `YOUR_GOOGLE_SHEET_ID` | Destination sheet |

## How to test

n8n: click **Manual Test**. It loads `samples/lead.json`.

Webhook:

```bash
curl -X POST "$N8N_WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d @automations/01-inbound-lead-qualifier/samples/lead.json
```

You should get a score, a one-line summary, a new sheet row, and a Slack message.

A colder sample is in `samples/lead-cold.json`.

## Cost notes

One short model call per lead. With a small model such as `gpt-4o-mini`, this is usually a fraction of a cent per lead. Sheets and Slack API calls sit inside normal free or low-cost tiers for small volume.

## Make it yours

- Change the scoring rubric in the system prompt. Add "must mention a timeline" or your own fit rules.
- Route hot leads to a different Slack channel.
- Write to HubSpot, Attio, or Airtable instead of Sheets.
- Reject leads that have no email before the model runs. The Code node already requires email and message.
