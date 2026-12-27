import unittest

from examples import ANSWERS, POLICY
from checker import check


class CheckerTests(unittest.TestCase):
    def test_demo_answers(self):
        expected = {
            "Supported": ["supported"],
            "Unsupported": ["unsupported"],
            "Mixed": ["supported", "unsupported"],
            "Contradiction": ["contradicted"],
            "Off topic": ["unsupported"],
        }
        for name, answer in ANSWERS.items():
            with self.subTest(name=name):
                results = check(POLICY, answer)
                self.assertEqual([r.verdict for r in results], expected[name])
                for result in results:
                    if result.verdict == "unsupported":
                        self.assertIsNone(result.evidence)
                    else:
                        self.assertEqual(result.evidence, "Loans last 14 days.")

    def test_mixed_claims_preserve_order(self):
        results = check(POLICY, ANSWERS["Mixed"])
        self.assertEqual([r.claim for r in results],
                         ["Loans last 14 days", "renewals are free."])

    def test_negation(self):
        result, = check("Guests can swim.", "Guests cannot swim.")
        self.assertEqual(result.verdict, "contradicted")

    def test_keep_lists_together(self):
        policy = "We accept cash and cards."
        result, = check(policy, policy)
        self.assertEqual(result.verdict, "supported")

    def test_quantity_and_role_changes(self):
        cases = [
            (POLICY, "Members can borrow 4 books."),
            ("Refunds take 7 business days.", "Refunds take 7 days."),
            ("Stores pay customers.", "Customers pay stores."),
            ("Shipping is free for members.", "Shipping is free."),
            ("Fees are 10%.", "Fees are $10."),
        ]
        for reference, answer in cases:
            with self.subTest(answer=answer):
                self.assertEqual(check(reference, answer)[0].verdict, "unsupported")

    def test_equivalent_wording(self):
        result, = check(POLICY, "Members may borrow at most four books.")
        self.assertEqual(result.verdict, "supported")

    def test_separate_sentences(self):
        results = check(POLICY, "Loans last 14 days. Loans last 21 days.")
        self.assertEqual([r.verdict for r in results], ["supported", "contradicted"])

    def test_empty_input(self):
        self.assertEqual(check(POLICY, ""), [])
        self.assertEqual(check("", "Shipping is free.")[0].verdict, "unsupported")

    def test_conditions_and_dates(self):
        for policy, answer in [
            ("If you subscribe, shipping is free and returns are free.", "Returns are free."),
            ("The office opens in May.", "The office opens in can."),
            ("Cash and cards are accepted.", "Cards are accepted and cash is banned."),
        ]:
            with self.subTest(policy=policy):
                self.assertNotIn("supported", [r.verdict for r in check(policy, answer)])

    def test_compound_subject(self):
        text = "Cash and cards are accepted."
        self.assertEqual(len(check(text, text)), 1)

    def test_command(self):
        import json
        import subprocess
        import sys
        from pathlib import Path

        command = [sys.executable, str(Path(__file__).with_name("checker.py"))]
        output = subprocess.check_output(command + [POLICY, ANSWERS["Mixed"], "--json"])
        self.assertEqual([r["verdict"] for r in json.loads(output)],
                         ["supported", "unsupported"])

    def test_support_policy(self):
        reference = ("Returns are accepted within 30 days. Shipping is not free. "
                     "Refunds take 5-7 business days.")
        answer = ("Returns are accepted within 30 days, but shipping is free. "
                  "Refunds take 5 to 7 business days. Exchanges are free.")
        results = check(reference, answer)
        self.assertEqual([r.verdict for r in results],
                         ["supported", "contradicted", "supported", "unsupported"])
        self.assertEqual(results[2].evidence, "Refunds take 5-7 business days.")

    def test_contracted_negation(self):
        for reference, answer in [
            ("Shipping is free.", "Shipping isn't free."),
            ("We accept returns.", "We don't accept returns."),
            ("We do not cover shipping.", "We cover shipping."),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(check(reference, answer)[0].verdict, "contradicted")

    def test_identifier_is_not_a_quantity(self):
        result, = check("Order 123 has shipped.", "Order 124 has shipped.")
        self.assertEqual(result.verdict, "unsupported")

    def test_shared_eligibility(self):
        policy = "For premium members, shipping is free and returns are free."
        self.assertEqual(check(policy, "Returns are free.")[0].verdict, "unsupported")

    def test_question_is_not_evidence(self):
        policy = "Is shipping free? No."
        self.assertEqual(check(policy, "Is shipping free.")[0].verdict, "unsupported")
        self.assertEqual(check("Shipping is free.", "Is shipping free?"), [])

    def test_prices(self):
        result, = check("Shipping costs $4.99.", "Shipping costs $9.99.")
        self.assertEqual(result.verdict, "contradicted")

    def test_independent_actions(self):
        results = check("Shipping costs $5.", "Shipping costs $5 and delivery takes 2 days.")
        self.assertEqual([r.verdict for r in results], ["supported", "unsupported"])

    def test_required_facts(self):
        results = check(POLICY, "Members may borrow at most four books.",
                        required=["Members can borrow up to 4 books.", "Loans last 14 days"])
        self.assertEqual([r.verdict for r in results], ["supported", "omitted"])
        self.assertEqual(results[1].claim, "Loans last 14 days.")

    def test_contradiction_is_already_reported(self):
        results = check(POLICY, "Loans last 30 days.", required=["Loans last 14 days"])
        self.assertEqual([r.verdict for r in results], ["contradicted"])

    def test_empty_answer_and_duplicate_requirements(self):
        results = check(POLICY, "", required=["Loans last 14 days.", "loans last 14 days"])
        self.assertEqual([r.verdict for r in results], ["omitted"])

    def test_required_fact_must_be_in_policy(self):
        for fact in ["Free delivery.", "Loans last 30 days.", "", "Loans last 14 days?"]:
            with self.subTest(fact=fact), self.assertRaises(ValueError):
                check(POLICY, "", required=[fact])

    def test_required_cli(self):
        import json
        import subprocess
        import sys
        from pathlib import Path

        command = [sys.executable, str(Path(__file__).with_name("checker.py"))]
        output = subprocess.check_output(command + [
            POLICY, "Loans last 14 days.", "--require", "Loans last 14 days",
            "--require", "Members can borrow up to 4 books.", "--json",
        ])
        self.assertEqual([r["verdict"] for r in json.loads(output)], ["supported", "omitted"])

    def test_week_equivalence(self):
        for claim, expected in [("Trials last two weeks.", "supported"),
                                ("Trials last one week.", "contradicted"),
                                ("Trials last 14 business days.", "unsupported")]:
            self.assertEqual(check("Trials last 14 days.", claim)[0].verdict, expected)

    def test_compatible_deadlines(self):
        result, = check("We reply within 48 hours.", "We reply within 24 hours.")
        self.assertEqual(result.verdict, "unsupported")

    def test_leading_condition_applies_to_both_benefits(self):
        for prefix in ["Until June 30", "With a receipt", "During sales",
                       "After registration", "Before noon"]:
            with self.subTest(prefix=prefix):
                policy = prefix + ", returns are free and refunds are instant."
                self.assertEqual(check(policy, "Refunds are instant.")[0].verdict, "unsupported")
                self.assertEqual(check(policy, policy)[0].verdict, "supported")

    def test_next_sentence_restricts_offer(self):
        policy = "Returns are free. This applies only to members."
        self.assertEqual(check(policy, "Returns are free.")[0].verdict, "unsupported")
        self.assertEqual(check(policy, policy)[0].evidence, policy)

    def test_only_before_applies_restricts_offer(self):
        policy = "Returns are free. This only applies to members."
        self.assertEqual(check(policy, "Returns are free.")[0].verdict, "unsupported")
        result, = check(policy, policy)
        self.assertEqual(result.evidence, policy)

    def test_money_formats(self):
        for a, b in [("$5", "$5.00"), ("$1,000", "$1000"), ("$1,000.50", "$1000.5")]:
            with self.subTest(amount=a):
                result, = check(f"Fees are {a}.", f"Fees are {b}.")
                self.assertEqual(result.verdict, "supported")
                self.assertEqual(result.evidence, f"Fees are {a}.")
        self.assertEqual(check("Fees are $1,000.", "Fees are $100.")[0].verdict, "contradicted")

    def test_markdown(self):
        policy = "1. Loans last **14 days**.\n2. Returns are free."
        results = check(policy, "- Loans last 14 days.\n* Returns are **free**.")
        self.assertEqual([r.verdict for r in results], ["supported", "supported"])
        self.assertIn(results[0].evidence, policy)

    def test_future_negation(self):
        self.assertEqual(check("We will refund you.", "We won't refund you.")[0].verdict,
                         "contradicted")
