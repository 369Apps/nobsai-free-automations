#!/usr/bin/env python3
"""Run each automation against sample data with a mocked LLM."""

from __future__ import annotations

import json
import sys
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "automations" / "01-inbound-lead-qualifier"))
sys.path.insert(0, str(ROOT / "automations" / "02-meeting-notes-to-action-items"))
sys.path.insert(0, str(ROOT / "automations" / "03-support-inbox-triage"))
sys.path.insert(0, str(ROOT / "automations" / "04-ask-your-docs"))
sys.path.insert(0, str(ROOT / "automations" / "05-weekly-kpi-digest"))

from qualify import qualify_lead
from extract import extract_actions, load_notes
from triage import triage_email
from ask import answer_question
from digest import build_digest
from rag import load_chunks, retrieve
from shared.io import read_csv_rows, read_json, read_text
from shared.llm import parse_json_object


def mock_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class LeadQualifierTests(unittest.TestCase):
    def test_scores_sample_lead(self):
        payload = read_json(ROOT / "automations/01-inbound-lead-qualifier/samples/lead.json")
        mock = mock_text(ROOT / "automations/01-inbound-lead-qualifier/samples/mock-llm-response.json")
        result = qualify_lead(payload, mock_response=mock)
        self.assertEqual(result["email"], "jordan.hale@example.com")
        self.assertEqual(result["fit"], "hot")
        self.assertGreaterEqual(result["score"], 70)
        self.assertTrue(result["summary"])

    def test_rejects_missing_email(self):
        with self.assertRaises(ValueError):
            qualify_lead({"message": "hello"})


class MeetingNotesTests(unittest.TestCase):
    def test_extracts_owners_and_dates(self):
        notes = load_notes(ROOT / "automations/02-meeting-notes-to-action-items/samples/transcript.json")
        mock = mock_text(ROOT / "automations/02-meeting-notes-to-action-items/samples/mock-llm-response.json")
        result = extract_actions(notes, mock_response=mock)
        owners = {item["owner"] for item in result["action_items"]}
        self.assertIn("Sam Ortiz", owners)
        self.assertIn("Priya Shah", owners)
        self.assertIn("Riley Chen", result["recap_body"])
        self.assertIn("Wednesday", result["slack_text"])


class SupportTriageTests(unittest.TestCase):
    def test_drafts_and_never_sends(self):
        payload = read_json(ROOT / "automations/03-support-inbox-triage/samples/email.json")
        mock = mock_text(ROOT / "automations/03-support-inbox-triage/samples/mock-llm-response.json")
        result = triage_email(payload, mock_response=mock)
        self.assertEqual(result["category"], "billing")
        self.assertEqual(result["priority"], "urgent")
        self.assertFalse(result["send"])
        self.assertTrue(result["draft_reply"])
        self.assertEqual(result["reply_to"], "alex.rivera@example.com")
        self.assertTrue(result["draft_subject"].startswith("Re:"))


class AskDocsTests(unittest.TestCase):
    def test_retrieves_password_doc(self):
        docs = ROOT / "automations/04-ask-your-docs/samples/docs"
        chunks = load_chunks(docs)
        hits = retrieve("How do I reset a workspace password?", chunks, k=2)
        self.assertTrue(hits)
        self.assertEqual(hits[0][0].source, "account-help.md")

    def test_answers_from_docs_with_mock(self):
        mock = mock_text(ROOT / "automations/04-ask-your-docs/samples/mock-llm-response.json")
        result = answer_question(
            "How do I reset a workspace password?",
            ROOT / "automations/04-ask-your-docs/samples/docs",
            mock_response=mock,
        )
        self.assertFalse(result["unknown"])
        self.assertIn("account-help.md", result["sources"])
        self.assertIn("Reset password", result["answer"])

    def test_unknown_question_skips_model(self):
        result = answer_question(
            "xyzzy quantum banana helicopter",
            ROOT / "automations/04-ask-your-docs/samples/docs",
            mock_response='{"answer":"should not be used","sources":[],"unknown":false}',
        )
        self.assertTrue(result["unknown"])


class DigestTests(unittest.TestCase):
    def test_builds_digest_from_csv(self):
        rows = read_csv_rows(ROOT / "automations/05-weekly-kpi-digest/samples/kpis.csv")
        mock = mock_text(ROOT / "automations/05-weekly-kpi-digest/samples/mock-llm-response.json")
        result = build_digest(rows, mock_response=mock)
        self.assertEqual(result["row_count"], 5)
        self.assertIn("Lead volume", result["headline"])
        self.assertIn("Wins", result["slack_text"])


class SharedHelperTests(unittest.TestCase):
    def test_parse_fenced_json(self):
        parsed = parse_json_object("```json\n{\"ok\": true}\n```")
        self.assertTrue(parsed["ok"])


class AskDocsServerTests(unittest.TestCase):
    def test_health_endpoint(self):
        import server

        httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = httpd.server_address
            conn = HTTPConnection(host, port, timeout=5)
            conn.request("GET", "/health")
            response = conn.getresponse()
            body = json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
            self.assertTrue(body["ok"])
        finally:
            httpd.shutdown()
            httpd.server_close()


if __name__ == "__main__":
    unittest.main()
