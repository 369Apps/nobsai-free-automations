#!/usr/bin/env python3
"""Generate importable n8n workflow JSON for the first five automations.

The JSON files in each automation folder are the source of truth for users.
This script exists so node IDs, credentials placeholders, and connection
shape stay consistent if we regenerate.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NS = uuid.UUID("8c2d0f3a-6b11-4f0e-9c4a-1d7e5b8a9021")


CURRENT_WORKFLOW = "workflow"


def nid(name: str) -> str:
    return str(uuid.uuid5(NS, f"{CURRENT_WORKFLOW}:{name}"))


def creds(kind: str, cred_id: str, name: str) -> dict:
    return {kind: {"id": cred_id, "name": name}}


OPENAI = creds("openAiApi", "REPLACE_OPENAI_CREDENTIAL_ID", "OpenAI")
SHEETS = creds("googleSheetsOAuth2Api", "REPLACE_SHEETS_CREDENTIAL_ID", "Google Sheets")
SLACK = creds("slackApi", "REPLACE_SLACK_CREDENTIAL_ID", "Slack")
GMAIL = creds("gmailOAuth2", "REPLACE_GMAIL_CREDENTIAL_ID", "Gmail")


def node(
    name: str,
    ntype: str,
    version: float | int,
    position: list[int],
    parameters: dict,
    credentials: dict | None = None,
    extra: dict | None = None,
) -> dict:
    item = {
        "parameters": parameters,
        "id": nid(name),
        "name": name,
        "type": ntype,
        "typeVersion": version,
        "position": position,
    }
    if credentials:
        item["credentials"] = credentials
    if extra:
        item.update(extra)
    return item


def sticky(name: str, content: str, position: list[int], width: int = 420, height: int = 280) -> dict:
    return node(
        name,
        "n8n-nodes-base.stickyNote",
        1,
        position,
        {"content": content, "width": width, "height": height},
    )


def connect(pairs: list[tuple[str, str]]) -> dict:
    connections: dict = {}
    for src, dst in pairs:
        connections.setdefault(src, {"main": [[]]})
        connections[src]["main"][0].append({"node": dst, "type": "main", "index": 0})
    return connections


def connect_if(src: str, true_dst: str, false_dst: str | None = None) -> dict:
    true_branch = [{"node": true_dst, "type": "main", "index": 0}]
    false_branch = [{"node": false_dst, "type": "main", "index": 0}] if false_dst else []
    return {src: {"main": [true_branch, false_branch]}}


def merge_connections(*parts: dict) -> dict:
    merged: dict = {}
    for part in parts:
        for src, outputs in part.items():
            if src not in merged:
                merged[src] = outputs
                continue
            # append extra targets on the first main output
            merged[src]["main"][0].extend(outputs["main"][0])
    return merged


def workflow(name: str, nodes: list[dict], connections: dict) -> dict:
    return {
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {"executionOrder": "v1"},
        "pinData": {},
        "meta": {"templateCredsSetupCompleted": False},
        "tags": [],
    }


def openai_node(name: str, position: list[int], system: str, user_expr: str, json_output: bool = True) -> dict:
    return node(
        name,
        "@n8n/n8n-nodes-langchain.openAi",
        1.8,
        position,
        {
            "resource": "text",
            "operation": "message",
            "modelId": {
                "__rl": True,
                "mode": "list",
                "value": "gpt-4o-mini",
                "cachedResultName": "GPT-4O-MINI",
            },
            "messages": {
                "values": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_expr},
                ]
            },
            "jsonOutput": json_output,
            "options": {"temperature": 0.2},
        },
        OPENAI,
    )


def slack_node(name: str, position: list[int], text_expr: str) -> dict:
    return node(
        name,
        "n8n-nodes-base.slack",
        2.2,
        position,
        {
            "resource": "message",
            "operation": "post",
            "select": "channel",
            "channelId": {"__rl": True, "mode": "name", "value": "#automations"},
            "messageType": "text",
            "text": text_expr,
            "otherOptions": {"includeLinkToWorkflow": False},
        },
        SLACK,
    )


def sheets_append(name: str, position: list[int]) -> dict:
    return node(
        name,
        "n8n-nodes-base.googleSheets",
        4.5,
        position,
        {
            "resource": "sheet",
            "operation": "append",
            "documentId": {"__rl": True, "mode": "id", "value": "YOUR_GOOGLE_SHEET_ID"},
            "sheetName": {"__rl": True, "mode": "name", "value": "Leads"},
            "columns": {"mappingMode": "autoMapInputData", "value": {}},
            "options": {},
        },
        SHEETS,
    )


def sheets_read(name: str, position: list[int], sheet: str) -> dict:
    return node(
        name,
        "n8n-nodes-base.googleSheets",
        4.5,
        position,
        {
            "resource": "sheet",
            "operation": "read",
            "documentId": {"__rl": True, "mode": "id", "value": "YOUR_GOOGLE_SHEET_ID"},
            "sheetName": {"__rl": True, "mode": "name", "value": sheet},
            "options": {},
        },
        SHEETS,
    )


PARSE_JSON_JS = r"""
const incoming = $input.item.json;
let content = incoming.message?.content ?? incoming.choices?.[0]?.message?.content ?? incoming;

if (typeof content === 'string') {
  let cleaned = content.trim();
  if (cleaned.startsWith('```')) {
    cleaned = cleaned.replace(/^```json\s*/i, '').replace(/^```\s*/i, '').replace(/```$/, '').trim();
  }
  content = JSON.parse(cleaned);
}

if (content && typeof content === 'object' && content.content && typeof content.content === 'object') {
  content = content.content;
}
""".strip()


def lead_qualifier() -> dict:
    global CURRENT_WORKFLOW
    CURRENT_WORKFLOW = "01-inbound-lead-qualifier"
    sample = {
        "name": "Jordan Hale",
        "email": "jordan.hale@example.com",
        "company": "Northline Studio",
        "role": "Operations lead",
        "budget": "8-12k",
        "timeline": "this quarter",
        "message": "We need a support inbox triage flow and a weekly KPI digest. Team of 12. Can start in March.",
        "source": "website-form",
    }
    nodes = [
        sticky(
            "Setup",
            "## Inbound lead qualifier\n\n1. Add OpenAI, Google Sheets, and Slack credentials.\n2. Replace `YOUR_GOOGLE_SHEET_ID`.\n3. Point Slack at your channel.\n4. POST the sample JSON to the webhook, or run the Manual Trigger.\n\nSheet columns: name, email, company, role, budget, timeline, message, source, score, fit, summary, next_step.",
            [-520, -280],
            460,
            320,
        ),
        node(
            "Lead Webhook",
            "n8n-nodes-base.webhook",
            2,
            [-480, 80],
            {
                "httpMethod": "POST",
                "path": "lead-qualifier",
                "responseMode": "lastNode",
                "options": {},
            },
            extra={"webhookId": nid("lead-webhook-id")},
        ),
        node("Manual Test", "n8n-nodes-base.manualTrigger", 1, [-480, 280], {}),
        node(
            "Sample Lead",
            "n8n-nodes-base.set",
            3.4,
            [-240, 280],
            {
                "mode": "raw",
                "jsonOutput": json.dumps(sample, indent=2),
                "options": {},
            },
        ),
        node(
            "Normalize Lead",
            "n8n-nodes-base.code",
            2,
            [0, 160],
            {
                "mode": "runOnceForEachItem",
                "jsCode": """
const body = $json.body && typeof $json.body === 'object' ? $json.body : $json;
const lead = {
  name: String(body.name || '').trim(),
  email: String(body.email || '').trim(),
  company: String(body.company || '').trim(),
  role: String(body.role || '').trim(),
  budget: String(body.budget || '').trim(),
  timeline: String(body.timeline || '').trim(),
  message: String(body.message || body.notes || '').trim(),
  source: String(body.source || 'webhook').trim(),
};
if (!lead.email || !lead.message) {
  throw new Error('Lead needs at least email and message');
}
return { json: lead };
""".strip(),
            },
        ),
        openai_node(
            "Score Lead",
            [260, 160],
            "You qualify inbound leads for a small AI automation studio. Return JSON only with keys: score (0-100 integer), fit (hot|warm|cold), summary (one sentence), next_step (one sentence), reasons (array of short strings). Score higher when budget, timeline, and a concrete problem are present. Do not invent facts.",
            "=Name: {{ $json.name }}\\nEmail: {{ $json.email }}\\nCompany: {{ $json.company }}\\nRole: {{ $json.role }}\\nBudget: {{ $json.budget }}\\nTimeline: {{ $json.timeline }}\\nMessage: {{ $json.message }}",
        ),
        node(
            "Parse Score",
            "n8n-nodes-base.code",
            2,
            [520, 160],
            {
                "mode": "runOnceForEachItem",
                "jsCode": PARSE_JSON_JS
                + "\nconst lead = $('Normalize Lead').item.json;\nreturn { json: { ...lead, ...content, score: Number(content.score || 0) } };",
            },
        ),
        sheets_append("Save to Sheet", [780, 160]),
        slack_node(
            "Alert Slack",
            [1040, 160],
            "=*New lead:* {{ $('Parse Score').item.json.name }} ({{ $('Parse Score').item.json.company }})\\n*Score:* {{ $('Parse Score').item.json.score }} · {{ $('Parse Score').item.json.fit }}\\n{{ $('Parse Score').item.json.summary }}\\n*Next:* {{ $('Parse Score').item.json.next_step }}\\n{{ $('Parse Score').item.json.email }}",
        ),
    ]
    connections = merge_connections(
        connect(
            [
                ("Lead Webhook", "Normalize Lead"),
                ("Manual Test", "Sample Lead"),
                ("Sample Lead", "Normalize Lead"),
                ("Normalize Lead", "Score Lead"),
                ("Score Lead", "Parse Score"),
                ("Parse Score", "Save to Sheet"),
                ("Save to Sheet", "Alert Slack"),
            ]
        )
    )
    return workflow("01 Inbound Lead Qualifier", nodes, connections)


def meeting_notes() -> dict:
    global CURRENT_WORKFLOW
    CURRENT_WORKFLOW = "02-meeting-notes-to-action-items"
    sample_text = (
        "Weekly ops sync, 12 March.\\n"
        "Present: Riley Chen, Sam Ortiz, Priya Shah.\\n"
        "Decision: ship the support triage draft flow this Friday, drafts only, no auto-send.\\n"
        "Sam will connect Gmail by Wednesday.\\n"
        "Priya will write the Slack recap template by Thursday.\\n"
        "Open question: do we keep a human review step for billing emails? Riley will decide by Monday.\\n"
        "Next meeting: 19 March."
    )
    nodes = [
        sticky(
            "Setup",
            "## Meeting notes to action items\n\n1. Add OpenAI, Slack, and Gmail credentials.\n2. Set the recap recipient in Parse Actions.\n3. POST transcript text, or run Manual Test.\n\nThe workflow never invents owners. If a date is missing, it stays blank.",
            [-520, -260],
            440,
            280,
        ),
        node(
            "Notes Webhook",
            "n8n-nodes-base.webhook",
            2,
            [-480, 80],
            {
                "httpMethod": "POST",
                "path": "meeting-notes",
                "responseMode": "lastNode",
                "options": {},
            },
            extra={"webhookId": nid("notes-webhook-id")},
        ),
        node("Manual Test", "n8n-nodes-base.manualTrigger", 1, [-480, 280], {}),
        node(
            "Sample Transcript",
            "n8n-nodes-base.set",
            3.4,
            [-240, 280],
            {
                "mode": "raw",
                "jsonOutput": json.dumps(
                    {
                        "title": "Weekly ops sync",
                        "transcript": sample_text.replace("\\n", "\n"),
                        "recap_to": "you@example.com",
                    },
                    indent=2,
                ),
                "options": {},
            },
        ),
        node(
            "Normalize Notes",
            "n8n-nodes-base.code",
            2,
            [0, 160],
            {
                "mode": "runOnceForEachItem",
                "jsCode": """
const body = $json.body && typeof $json.body === 'object' ? $json.body : $json;
const transcript = String(body.transcript || body.text || body.notes || '').trim();
if (!transcript) {
  throw new Error('Send transcript, text, or notes');
}
return {
  json: {
    title: String(body.title || 'Meeting notes').trim(),
    transcript,
    recap_to: String(body.recap_to || 'you@example.com').trim(),
  },
};
""".strip(),
            },
        ),
        openai_node(
            "Extract Actions",
            [260, 160],
            "Extract meeting outcomes. Return JSON only with keys: summary (2-3 sentences), decisions (array of strings), action_items (array of {task, owner, due}), open_questions (array of strings). Use empty string when owner or due date is missing. Do not invent people or dates.",
            "=Title: {{ $json.title }}\\n\\nTranscript:\\n{{ $json.transcript }}",
        ),
        node(
            "Parse Actions",
            "n8n-nodes-base.code",
            2,
            [520, 160],
            {
                "mode": "runOnceForEachItem",
                "jsCode": PARSE_JSON_JS
                + """
const src = $('Normalize Notes').item.json;
const actions = Array.isArray(content.action_items) ? content.action_items : [];
const lines = actions.map((item, i) => {
  const owner = item.owner || 'unassigned';
  const due = item.due || 'no date';
  return `${i + 1}. ${item.task} (${owner}, ${due})`;
});
const recap = [
  src.title,
  '',
  content.summary || '',
  '',
  'Decisions:',
  ...((content.decisions || []).map((d) => `- ${d}`)),
  '',
  'Action items:',
  ...(lines.length ? lines : ['- none']),
  '',
  'Open questions:',
  ...(((content.open_questions || []).map((q) => `- ${q}`)) || ['- none']),
].join('\\n');
return {
  json: {
    ...src,
    ...content,
    slack_text: `*${src.title}*\\n${content.summary || ''}\\n\\n*Actions*\\n${lines.join('\\n') || 'None'}`,
    recap_subject: `Recap: ${src.title}`,
    recap_body: recap,
  },
};
""",
            },
        ),
        slack_node("Post to Slack", [780, 80], "={{ $json.slack_text }}"),
        node(
            "Email Recap",
            "n8n-nodes-base.gmail",
            2.1,
            [780, 240],
            {
                "resource": "message",
                "operation": "send",
                "sendTo": "={{ $('Parse Actions').item.json.recap_to }}",
                "subject": "={{ $('Parse Actions').item.json.recap_subject }}",
                "emailType": "text",
                "message": "={{ $('Parse Actions').item.json.recap_body }}",
                "options": {"appendAttribution": False},
            },
            GMAIL,
        ),
    ]
    connections = merge_connections(
        connect(
            [
                ("Notes Webhook", "Normalize Notes"),
                ("Manual Test", "Sample Transcript"),
                ("Sample Transcript", "Normalize Notes"),
                ("Normalize Notes", "Extract Actions"),
                ("Extract Actions", "Parse Actions"),
                ("Parse Actions", "Post to Slack"),
            ]
        ),
        {"Parse Actions": {"main": [[{"node": "Email Recap", "type": "main", "index": 0}]]}},
    )
    return workflow("02 Meeting Notes to Action Items", nodes, connections)


def support_triage() -> dict:
    global CURRENT_WORKFLOW
    CURRENT_WORKFLOW = "03-support-inbox-triage"
    nodes = [
        sticky(
            "Setup",
            "## Support inbox triage\n\nThis workflow drafts replies. It never sends them.\n\n1. Add Gmail and OpenAI credentials.\n2. Run Manual Test first with the sample email.\n3. Turn on the Gmail Trigger only after drafts look right.",
            [-560, -260],
            460,
            280,
        ),
        node(
            "Gmail Trigger",
            "n8n-nodes-base.gmailTrigger",
            1.2,
            [-500, 40],
            {
                "pollTimes": {"item": [{"mode": "everyMinute"}]},
                "simple": False,
                "filters": {},
                "options": {},
            },
            GMAIL,
            extra={"webhookId": nid("gmail-trigger-id")},
        ),
        node("Manual Test", "n8n-nodes-base.manualTrigger", 1, [-500, 260], {}),
        node(
            "Sample Email",
            "n8n-nodes-base.set",
            3.4,
            [-260, 260],
            {
                "mode": "raw",
                "jsonOutput": json.dumps(
                    {
                        "id": "sample-message-1",
                        "threadId": "sample-thread-1",
                        "from": "Alex Rivera <alex.rivera@example.com>",
                        "subject": "Invoice looks wrong",
                        "text": "Hi, invoice 1842 shows 12 seats but we only have 9 active users. Can you check before Friday? Thanks, Alex",
                    },
                    indent=2,
                ),
                "options": {},
            },
        ),
        node(
            "Normalize Email",
            "n8n-nodes-base.code",
            2,
            [0, 140],
            {
                "mode": "runOnceForEachItem",
                "jsCode": """
const from = $json.from?.text || $json.from || $json.From || '';
const subject = $json.subject || $json.Subject || '(no subject)';
const text = $json.text || $json.snippet || $json.textPlain || $json.body || '';
const threadId = $json.threadId || $json.thread_id || '';
const messageId = $json.id || $json.messageId || '';
if (!String(text).trim()) {
  throw new Error('Email body is empty');
}
return {
  json: {
    from: String(from),
    subject: String(subject),
    text: String(text),
    threadId: String(threadId),
    messageId: String(messageId),
  },
};
""".strip(),
            },
        ),
        openai_node(
            "Triage Email",
            [260, 140],
            "You triage support email. Return JSON only with keys: category (billing|bug|how_to|account|other), priority (urgent|normal|low), sentiment (frustrated|neutral|positive), needs_human (boolean), summary (one sentence), draft_reply (plain text, helpful, no promises about refunds or timelines you cannot keep). Never claim the reply was sent.",
            "=From: {{ $json.from }}\\nSubject: {{ $json.subject }}\\n\\n{{ $json.text }}",
        ),
        node(
            "Parse Triage",
            "n8n-nodes-base.code",
            2,
            [520, 140],
            {
                "mode": "runOnceForEachItem",
                "jsCode": PARSE_JSON_JS
                + """
const email = $('Normalize Email').item.json;
const replyTo = (email.from.match(/<([^>]+)>/) || [null, email.from])[1];
return {
  json: {
    ...email,
    ...content,
    reply_to: replyTo,
    draft_subject: email.subject.toLowerCase().startsWith('re:') ? email.subject : `Re: ${email.subject}`,
  },
};
""",
            },
        ),
        node(
            "Create Draft Reply",
            "n8n-nodes-base.gmail",
            2.1,
            [780, 140],
            {
                "resource": "draft",
                "operation": "create",
                "subject": "={{ $('Parse Triage').item.json.draft_subject }}",
                "emailType": "text",
                "message": "={{ $('Parse Triage').item.json.draft_reply }}",
                "options": {
                    "sendTo": "={{ $('Parse Triage').item.json.reply_to }}",
                    "threadId": "={{ $('Parse Triage').item.json.threadId }}",
                },
            },
            GMAIL,
        ),
    ]
    connections = connect(
        [
            ("Gmail Trigger", "Normalize Email"),
            ("Manual Test", "Sample Email"),
            ("Sample Email", "Normalize Email"),
            ("Normalize Email", "Triage Email"),
            ("Triage Email", "Parse Triage"),
            ("Parse Triage", "Create Draft Reply"),
        ]
    )
    return workflow("03 Support Inbox Triage", nodes, connections)


def ask_docs() -> dict:
    global CURRENT_WORKFLOW
    CURRENT_WORKFLOW = "04-ask-your-docs"
    nodes = [
        sticky(
            "Setup",
            "## Ask your docs\n\nThis n8n workflow calls the local Python bot.\n\n1. Start the bot: `python automations/04-ask-your-docs/server.py`\n2. Default URL is http://127.0.0.1:8787/chat\n3. POST `{ \"question\": \"...\" }` to the webhook, or run Manual Test.\n\nKeep the Python server running while this workflow is active.",
            [-520, -260],
            460,
            300,
        ),
        node(
            "Ask Webhook",
            "n8n-nodes-base.webhook",
            2,
            [-480, 80],
            {
                "httpMethod": "POST",
                "path": "ask-docs",
                "responseMode": "lastNode",
                "options": {},
            },
            extra={"webhookId": nid("ask-webhook-id")},
        ),
        node("Manual Test", "n8n-nodes-base.manualTrigger", 1, [-480, 280], {}),
        node(
            "Sample Question",
            "n8n-nodes-base.set",
            3.4,
            [-240, 280],
            {
                "mode": "raw",
                "jsonOutput": json.dumps(
                    {"question": "How do I reset a workspace password?"},
                    indent=2,
                ),
                "options": {},
            },
        ),
        node(
            "Normalize Question",
            "n8n-nodes-base.code",
            2,
            [0, 160],
            {
                "mode": "runOnceForEachItem",
                "jsCode": """
const body = $json.body && typeof $json.body === 'object' ? $json.body : $json;
const question = String(body.question || body.q || body.chatInput || '').trim();
if (!question) {
  throw new Error('Send a question');
}
return { json: { question } };
""".strip(),
            },
        ),
        node(
            "Ask Local Bot",
            "n8n-nodes-base.httpRequest",
            4.2,
            [260, 160],
            {
                "method": "POST",
                "url": "http://127.0.0.1:8787/chat",
                "sendBody": True,
                "specifyBody": "json",
                "jsonBody": '={{ JSON.stringify({ question: $json.question }) }}',
                "options": {},
            },
        ),
    ]
    connections = connect(
        [
            ("Ask Webhook", "Normalize Question"),
            ("Manual Test", "Sample Question"),
            ("Sample Question", "Normalize Question"),
            ("Normalize Question", "Ask Local Bot"),
        ]
    )
    return workflow("04 Ask Your Docs", nodes, connections)


def kpi_digest() -> dict:
    global CURRENT_WORKFLOW
    CURRENT_WORKFLOW = "05-weekly-kpi-digest"
    nodes = [
        sticky(
            "Setup",
            "## Weekly KPI digest\n\nRuns Mondays at 09:00 in the n8n instance timezone.\n\n1. Add Google Sheets, OpenAI, and Slack credentials.\n2. Replace `YOUR_GOOGLE_SHEET_ID`.\n3. Sheet name: KPIs. Columns: week, metric, value, previous_value, unit.\n4. Use Manual Test before you activate the schedule.",
            [-520, -260],
            460,
            300,
        ),
        node(
            "Monday 9am",
            "n8n-nodes-base.scheduleTrigger",
            1.2,
            [-480, 60],
            {
                "rule": {
                    "interval": [
                        {
                            "field": "weeks",
                            "triggerAtDay": [1],
                            "triggerAtHour": 9,
                            "triggerAtMinute": 0,
                        }
                    ]
                }
            },
        ),
        node("Manual Test", "n8n-nodes-base.manualTrigger", 1, [-480, 260], {}),
        sheets_read("Read KPIs", [-200, 140], "KPIs"),
        node(
            "Build Table",
            "n8n-nodes-base.code",
            2,
            [60, 140],
            {
                "mode": "runOnceForAllItems",
                "jsCode": """
const rows = $input.all().map((item) => item.json);
if (!rows.length) {
  throw new Error('No KPI rows found');
}
const lines = rows.map((row) => {
  const metric = row.metric || row.Metric;
  const value = row.value || row.Value;
  const previous = row.previous_value || row.previous || '';
  const unit = row.unit || '';
  const week = row.week || '';
  return `${week} | ${metric}: ${value}${unit} (previous ${previous}${unit})`;
});
return [{ json: { row_count: rows.length, table: lines.join('\\n') } }];
""".strip(),
            },
        ),
        openai_node(
            "Write Digest",
            [320, 140],
            "Write a short weekly KPI digest in plain English. Return JSON only with keys: headline (one sentence), summary (3-5 sentences), watchouts (array of short strings), wins (array of short strings). Use only the numbers provided. No hype.",
            "=KPI table:\\n{{ $json.table }}",
        ),
        node(
            "Parse Digest",
            "n8n-nodes-base.code",
            2,
            [580, 140],
            {
                "mode": "runOnceForEachItem",
                "jsCode": PARSE_JSON_JS
                + """
const watchouts = (content.watchouts || []).map((w) => `• ${w}`).join('\\n') || '• none';
const wins = (content.wins || []).map((w) => `• ${w}`).join('\\n') || '• none';
const slack_text = `*${content.headline || 'Weekly KPI digest'}*\\n${content.summary || ''}\\n\\n*Wins*\\n${wins}\\n\\n*Watchouts*\\n${watchouts}`;
return { json: { ...content, slack_text } };
""",
            },
        ),
        slack_node("Post Digest", [840, 140], "={{ $json.slack_text }}"),
    ]
    connections = connect(
        [
            ("Monday 9am", "Read KPIs"),
            ("Manual Test", "Read KPIs"),
            ("Read KPIs", "Build Table"),
            ("Build Table", "Write Digest"),
            ("Write Digest", "Parse Digest"),
            ("Parse Digest", "Post Digest"),
        ]
    )
    return workflow("05 Weekly KPI Digest", nodes, connections)


WORKFLOWS = {
    "automations/01-inbound-lead-qualifier/workflow.json": lead_qualifier,
    "automations/02-meeting-notes-to-action-items/workflow.json": meeting_notes,
    "automations/03-support-inbox-triage/workflow.json": support_triage,
    "automations/04-ask-your-docs/workflow.json": ask_docs,
    "automations/05-weekly-kpi-digest/workflow.json": kpi_digest,
}


def main() -> None:
    for relative, builder in WORKFLOWS.items():
        path = ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(builder(), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {relative}")


if __name__ == "__main__":
    main()
