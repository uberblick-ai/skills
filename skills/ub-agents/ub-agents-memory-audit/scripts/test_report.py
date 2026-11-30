"""Offline checks for the audit report and its JSON input."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import report


def audit():
    return {
        "workspace": "test",
        "audited_at": "2026-11-30T10:30:00Z",
        "directory_complete": True,
        "listed": 2,
        "read": 2,
        "checks": {
            **{check: {"status": "checked"} for check in report.CHECKS},
            "review_state": {"status": "skipped", "note": "Requires #2750."},
            "not_confirmed": {"status": "skipped", "note": "Requires #2749."},
        },
        "proposals": [],
    }


def proposal():
    return {
        "number": 1,
        "title": "Old <script>alert(1)</script> memory",
        "memory_ids": ["0a2772c3-20c6-4cce-a934-e9904fb927a9"],
        "findings": [
            {"check": "belongs_elsewhere", "evidence": "AGENTS.md:42 covers it."},
            {"check": "gap_closed", "evidence": "The source PR merged."},
        ],
        "recommendation": "Archive after approval.",
    }


class ReportTests(unittest.TestCase):
    def test_counts_distinguish_zero_from_unavailable_checks(self):
        record = audit()
        record["proposals"].append(proposal())
        html = report.render(record)
        self.assertIn('Belongs elsewhere</th><td>1</td><td>checked', html)
        self.assertIn('Gap closed</th><td>1</td><td>checked', html)
        self.assertIn('Weak scope</th><td>0</td><td>checked', html)
        self.assertIn('Review state</th><td>n/a</td><td>skipped</td><td>Requires #2750.', html)
        self.assertIn('Not confirmed</th><td>n/a</td><td>skipped</td><td>Requires #2749.', html)
        self.assertIn('Decision pending.', html)
        self.assertNotIn('<script>', html)

    def test_partial_review_shows_diff_and_keeps_baseline_caveat(self):
        record = audit()
        record["checks"]["review_state"] = {"status": "partial", "note": "Reviewed scope unavailable."}
        item = proposal()
        item["findings"].append({
            "check": "review_state",
            "evidence": "Changed since review.",
            "diff": "- use <old>\n+ use <new>",
        })
        item["decision"] = {"action": "keep", "status": "kept", "result": "Will review in the web app."}
        record["proposals"].append(item)
        html = report.render(record)
        self.assertIn('Review state</th><td>1</td><td>partial</td><td>Reviewed scope unavailable.', html)
        self.assertIn("- use &lt;old&gt;\n+ use &lt;new&gt;", html)
        self.assertIn("keep (kept). Will review in the web app.", html)
        self.assertNotIn("Decision pending.", html)

    def test_empty_partial_pass_calls_out_missing_inventory(self):
        record = audit()
        record["directory_complete"] = False
        record["read"] = 1
        html = report.render(record)
        self.assertIn("Read 1 of 2 listed live memories.", html)
        self.assertIn("Incomplete inventory.", html)
        self.assertIn("No proposals from the checks performed.", html)
        self.assertIn("Weak scope</th><td>0</td><td>partial</td><td>Covers only the memories read.", html)
        self.assertIn("Review state</th><td>n/a</td><td>skipped</td><td>Requires #2750.", html)
        self.assertNotIn("<td>checked</td>", html)

    def test_findings_cannot_count_toward_a_skipped_check(self):
        record = audit()
        item = proposal()
        item["findings"][0]["check"] = "review_state"
        record["proposals"].append(item)
        with self.assertRaisesRegex(ValueError, "finding for skipped check review_state"):
            report.render(record)

    def test_cli_leaves_json_intact_and_keeps_report_on_invalid_input(self):
        record = audit()
        record["workspace"] = "Büro"
        with tempfile.TemporaryDirectory() as directory:
            audit_path = Path(directory) / "audit.json"
            report_path = Path(directory) / "audit.html"
            original = json.dumps(record, ensure_ascii=False)
            audit_path.write_text(original, encoding="utf-8")
            command = [sys.executable, report.__file__, str(audit_path)]
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), str(report_path))
            self.assertEqual(audit_path.read_text(encoding="utf-8"), original)
            html = report_path.read_text(encoding="utf-8")
            self.assertIn("Büro", html)
            audit_path.write_text("{}", encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("workspace must be a nonempty string", result.stderr)
            self.assertEqual(report_path.read_text(encoding="utf-8"), html)
            # A lone surrogate parses as JSON but can't be encoded as UTF-8.
            audit_path.write_text(json.dumps(record).replace("B\\u00fcro", "\\ud800"), encoding="utf-8")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(report_path.read_text(encoding="utf-8"), html)
            self.assertEqual(sorted(p.name for p in Path(directory).iterdir()), ["audit.html", "audit.json"])
