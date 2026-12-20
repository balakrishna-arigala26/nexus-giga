"""Regression checks for the reports served to the diagnostic console."""

import json
import os
import re
import unittest

API_URL = os.getenv("NEXUS_DEMO_TEST_API_URL")
V101_QUERY = (
    "The V-101 Vacuum Gripper on Line 4 stopped working and is flashing "
    "ERR-V101-01. Can you diagnose this?"
)
M204_QUERY = (
    "The M-204 conveyor motor is showing a high-temperature warning (WARN-M204-TEMP). "
    "What should maintenance check first?"
)


class DemoReportChecks(unittest.TestCase):
    def section(self, report, heading):
        # The report can use emoji and Markdown emphasis in its headings and body.
        sections = re.split(r"(?m)^#{2,6}[ \t]+([^\n]+)\n", report)
        for title, body in zip(sections[1::2], sections[2::2], strict=True):
            if heading.casefold() in title.casefold():
                return body.replace("*", "").replace("`", "").strip()
        self.fail(f"Missing {heading!r} section in report:\n{report}")

    def assert_manual_page_one(self, text, filename):
        self.assertRegex(
            text,
            rf"(?i){re.escape(filename)}(?:\s|[,(:—–-])*\b(?:page|p\.?)\s+1\b(?!\.\d)",
            f"Expected a page 1 citation for {filename}",
        )

    def assert_tickets(self, report, expected):
        history = self.section(report, "Maintenance History")
        tickets = set(re.findall(r"(?i)(?:#\s*|\bticket\s+)(\d+)\b", history))
        self.assertEqual(tickets, expected, history)

    def assert_v101_report(self, report):
        self.assert_manual_page_one(
            self.section(report, "Technical Manual Finding"), "V-101_Vacuum_Gripper_Manual.pdf"
        )
        self.assert_tickets(report, {"882", "904"})
        assessment = self.section(report, "Root Cause")
        self.assertRegex(
            assessment,
            r"(?i)\b(?:causes?|diagnosis)\b[^.!?\n]{0,160}\b(?:unconfirmed|pending (?:physical )?inspection|"
            r"(?:cannot be|can.t be|(?:is|are) not|(?:has|have) not been|(?:is|are) yet to be) "
            r"(?:confirmed|determined|established))\b"
            r"|\bunconfirmed (?:but (?:plausible|likely) )?(?:(?:root|current) )?(?:causes?|contributors?)\b"
            r"|\b(?:both|all) (?:are |remain )?unconfirmed\b|\bno confirmed (?:root )?cause\b"
            r"|\bneither (?:cause|candidate|possibility) can be (?:confirmed|established as definitive)\b"
            r"|\b(?:current|available) evidence (?:does not|cannot) (?:confirm|establish|determine) "
            r"(?:the (?:current |root )?cause|which cause (?:is|was) active)\b",
            "V-101's current root cause must be explicitly unconfirmed",
        )
        self.assertNotRegex(
            assessment,
            r"(?i)\b(?:root )?cause (?:is|was|has been) (?:definitively )?(?:confirmed|definitive|established)\b"
            r"|\bthe confirmed (?:root )?cause (?:is|was)\b",
            "The root-cause assessment also claims certainty",
        )

    def assert_m204_report(self, report):
        manual = "M-204_Conveyor_Motor_Manual.pdf"
        self.assert_manual_page_one(self.section(report, "Technical Manual Finding"), manual)
        self.assert_tickets(report, {"1204", "1217"})
        action = self.section(report, "Recommended Action")
        first_check = re.split(
            r"(?im)^\s*(?:[-*+]\s+)?(?:2[.)]\s+|(?:second|next)\b)", action, maxsplit=1
        )[0]
        airflow_check = re.search(r"(?i)\b(?:airflow|cooling[- ]air|inlet screen)\b", first_check)
        self.assertIsNotNone(airflow_check, f"Expected cooling airflow first:\n{action}")
        self.assertNotRegex(
            first_check[:airflow_check.start()],
            r"(?i)\b(?:conveyor load|belt tracking|motor current|temperature sensor)\b",
            "A different diagnostic check precedes airflow",
        )
        self.assert_manual_page_one(first_check, manual)
        self.assertRegex(
            first_check,
            r"(?i)\b(?:first|priority|order|step\s+1)\b|(?m:^\s*1[.)]\s)",
            "The manual citation should accompany the first diagnostic check",
        )
        self.assertNotRegex(
            report,
            r"(?i)\b(?:most frequent|most common|highest[- ]frequency|leading historical)\b",
            "The two demo tickets do not establish incident frequency",
        )


class DemoReportAssertionTests(DemoReportChecks):
    V101_REPORT = """### 📖 Technical Manual Finding
`V-101_Vacuum_Gripper_Manual.pdf`, p. 1 covers low vacuum pressure.
### 🗂️ Maintenance History
- **Ticket #882:** Worn suction pad.
- **Ticket #904:** Clogged filter.
### ✅ Root Cause
The current cause is unconfirmed pending physical inspection.
"""
    M204_REPORT = """### Technical Manual Finding
M-204_Conveyor_Motor_Manual.pdf (page 1) describes the warning.
### Maintenance History
- Ticket #1204 describes a blocked inlet.
- Ticket #1217 describes belt rubbing.
### Recommended Action
1. Verify cooling airflow first, following M-204_Conveyor_Motor_Manual.pdf (page 1).
2. Check conveyor load and belt tracking.
"""

    def test_v101_rejects_incorrect_evidence_or_a_confirmed_cause(self):
        self.assert_v101_report(self.V101_REPORT)
        for assessment in (
            "A worn suction pad is an unconfirmed but plausible cause.",
            "The error code is consistent with low vacuum pressure. A worn suction pad is an unconfirmed but plausible contributor.",
            "The fault may have two causes. Both causes are unconfirmed pending physical inspection.",
            "A worn pad or an air leak is likely. Neither cause can be established as definitive without on-site inspection.",
            "Current evidence does not establish which cause is active.",
            "No confirmed root cause is available.",
        ):
            with self.subTest(assessment=assessment):
                self.assert_v101_report(self.V101_REPORT.replace(
                    "The current cause is unconfirmed pending physical inspection.", assessment,
                ))
        for old, new in (
            ("p. 1", "p. 10"),
            ("#904", "#1217"),
            ("unconfirmed pending physical inspection", "confirmed. A leak is unconfirmed"),
            ("The current cause is unconfirmed pending physical inspection.",
             "The confirmed root cause is a worn pad. Neither candidate can be confirmed without inspection."),
        ):
            with self.subTest(regression=new), self.assertRaises(AssertionError):
                self.assert_v101_report(self.V101_REPORT.replace(old, new))

    def test_m204_rejects_wrong_priority_missing_citation_and_frequency_claims(self):
        self.assert_m204_report(self.M204_REPORT)
        for old, new in (
            ("(page 1) describes", "(page 2) describes"),
            ("#1217", "#904"),
            ("Verify cooling airflow first", "Check conveyor load first, then verify cooling airflow"),
            (", following M-204_Conveyor_Motor_Manual.pdf (page 1)", ""),
            ("Verify cooling airflow first", "Verify cooling airflow first for the most frequent cause"),
        ):
            with self.subTest(regression=new), self.assertRaises(AssertionError):
                self.assert_m204_report(self.M204_REPORT.replace(old, new))


@unittest.skipUnless(API_URL, "Set NEXUS_DEMO_TEST_API_URL to run the live demo checks")
class LiveDemoReportTests(DemoReportChecks):
    def fetch_report(self, query):
        import httpx

        endpoint = f"{API_URL.rstrip('/')}/api/diagnose"
        chunks = []
        finished = False
        with httpx.Client(timeout=httpx.Timeout(150.0, connect=5.0), trust_env=False) as client:
            with client.stream("POST", endpoint, json={"query": query}) as response:
                response.raise_for_status()
                self.assertEqual(response.headers["content-type"].split(";")[0], "text/event-stream")
                for line in response.iter_lines():
                    if not line.startswith("data: "):
                        continue
                    event = json.loads(line.removeprefix("data: "))
                    if event["status"] == "error":
                        self.fail(f"The diagnostic API returned an error: {event['message']}")
                    if event["status"] == "chunk":
                        chunks.append(event["text"])
                    if event["status"] == "complete":
                        finished = True
                        break
        self.assertTrue(finished, "The diagnostics stream ended without a completion event")
        self.assertTrue(chunks, "The diagnostics stream returned no report")
        return "".join(chunks)

    def test_v101_report(self):
        self.assert_v101_report(self.fetch_report(V101_QUERY))

    def test_m204_report(self):
        self.assert_m204_report(self.fetch_report(M204_QUERY))
