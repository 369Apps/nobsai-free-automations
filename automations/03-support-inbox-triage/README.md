# Support inbox triage

Reads a support email, labels and prioritizes it, and saves a draft reply. It never sends.

**Who it's for:** small teams that want a first draft in Gmail without handing the inbox to an unsupervised sender.

## Flow

```
Gmail message (or sample email)
        |
        v
  LLM labels, prioritizes, drafts
        |
        v
  Gmail draft on the same thread
```

## Setup (under 10 minutes)

1. Import `workflow.json` into n8n.
2. Attach Gmail and OpenAI credentials.
3. Run **Manual Test** first. It uses `samples/email.json` and still creates a real Gmail draft once credentials are connected.
4. When the drafts look right, turn on the Gmail Trigger. Keep a search filter so it only sees support mail.

Python alternative:

```bash
export OPENAI_API_KEY=your-openai-api-key
python3 automations/03-support-inbox-triage/triage.py
```

The Python script prints the label, priority, and draft. It does not touch Gmail.

## Credentials

| Placeholder | Used for |
| --- | --- |
| Gmail OAuth | Reading mail and creating drafts |
| OpenAI credential / `OPENAI_API_KEY` | Triage and draft text |

## How to test

1. Run **Manual Test** in n8n, or run the Python script on `samples/email.json`.
2. Confirm the output has `category`, `priority`, and `draft_reply`.
3. Confirm Gmail shows a draft, and that nothing was sent.
4. Try `samples/email-howto.json` for a lower-stakes question.

The workflow has no Send operation. Leave it that way unless you add a human approval step.

## Cost notes

One model call per email. Draft creation is a normal Gmail API call. Polling every minute is fine for a small inbox. Slow the trigger down if you get a lot of mail.

## Make it yours

- Add Gmail labels after you create them in the inbox and paste the label IDs.
- Skip drafts for `low` priority how-to mail and only Slack those.
- Add a second model pass that checks the draft against your refund policy.
- Route `urgent` billing mail to a human in Slack before anyone opens the draft.
