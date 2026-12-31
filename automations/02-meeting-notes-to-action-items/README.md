# Meeting notes to action items

Turns transcript text into decisions, owners, and dates, then posts a Slack recap and emails a summary.

**Who it's for:** anyone who leaves a meeting with messy notes and wants a clean list of who owes what.

## Flow

```
Transcript text (webhook or paste)
        |
        v
  LLM extracts decisions, owners, dates
        |
        +--> Slack recap
        +--> Email recap
```

## Setup (under 10 minutes)

1. Import `workflow.json` into n8n.
2. Attach OpenAI, Slack, and Gmail credentials. Placeholder IDs are in the JSON.
3. Change `you@example.com` in the sample / Normalize step if you want recaps to go somewhere else.
4. POST transcript JSON to the webhook, or run **Manual Test**.

Python alternative:

```bash
export OPENAI_API_KEY=your-openai-api-key
python3 automations/02-meeting-notes-to-action-items/extract.py
```

The Python script prints the recap. It does not send Slack or email.

## Credentials

| Placeholder | Used for |
| --- | --- |
| OpenAI credential / `OPENAI_API_KEY` | Extraction |
| Slack API | Channel recap |
| Gmail OAuth | Sending the recap email |
| `RECAP_EMAIL_TO` | Python env hint; n8n uses `recap_to` on the payload |

## How to test

Use `samples/transcript.json` or `samples/transcript.txt`.

```bash
curl -X POST "$N8N_WEBHOOK_URL" \
  -H "Content-Type: application/json" \
  -d @automations/02-meeting-notes-to-action-items/samples/transcript.json
```

Check that owners and dates match the transcript. The sample names Sam, Priya, and Riley on purpose. If the model invents a fourth person, tighten the prompt.

## Cost notes

One model call per meeting. Transcripts of a few thousand tokens stay cheap on a small model. Email and Slack are negligible at weekly volume.

## Make it yours

- Drop the email branch if Slack is enough.
- Write action items to Linear, Asana, or a Google Sheet.
- Add a "do not invent owners" check that flags items with an empty owner.
- Point a meeting recorder's export at the webhook.
