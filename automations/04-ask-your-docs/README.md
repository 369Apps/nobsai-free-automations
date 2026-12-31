# Ask-your-docs bot

Answers questions from a folder of markdown and text files through a small chat endpoint.

**Who it's for:** builders who want a simple RAG demo they can read in one sitting, without a vector database.

## Flow

```
Question
   |
   v
Load .md / .txt docs
   |
   v
Pick the closest chunks (TF-IDF)
   |
   v
LLM answers from those chunks only
   |
   v
JSON: answer + sources
```

## Setup (under 10 minutes)

Python is the main version. n8n is a thin webhook in front of it.

```bash
export OPENAI_API_KEY=your-openai-api-key
python3 automations/04-ask-your-docs/server.py
```

In another terminal:

```bash
curl -X POST http://127.0.0.1:8787/chat \
  -H "Content-Type: application/json" \
  -d @automations/04-ask-your-docs/samples/question.json
```

Or ask once from the command line:

```bash
python3 automations/04-ask-your-docs/ask.py "How do I reset a workspace password?"
```

To use n8n, start the Python server, import `workflow.json`, and POST to the n8n webhook. The HTTP node calls `http://127.0.0.1:8787/chat`. Change that URL if n8n runs in Docker (`host.docker.internal` is the usual swap).

Drop your own files into a folder and set `DOCS_DIR`.

## Credentials

| Placeholder | Used for |
| --- | --- |
| `OPENAI_API_KEY` | Writing the answer from retrieved chunks |
| `DOCS_DIR` | Folder of `.md` and `.txt` files |

No Slack, Gmail, or Sheets credentials are required.

## How to test

1. Ask the sample question. The answer should mention Settings, Security, and a 30 minute reset link, and cite `account-help.md`.
2. Ask something the docs do not cover, such as "What is the office wifi password?" The bot should say it does not know.
3. Hit `GET /health` and confirm `{"ok": true}`.

Retrieval runs locally. The model only sees the top chunks.

## Cost notes

Each question is one short model call plus local search. There is no embedding API and no hosted vector store. Cost stays close to a normal chat completion.

## Make it yours

- Swap TF-IDF for embeddings if the folder grows past a few dozen files.
- Add a simple HTML page in front of `/chat`.
- Log unanswered questions and write the missing doc.
- Put the server behind your own auth before you expose it.
