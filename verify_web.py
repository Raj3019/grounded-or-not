"""Check the browser rules against Python before deploying the playground."""
import csv
import json
import subprocess
from dataclasses import asdict
from pathlib import Path

from checker import check
from examples import POLICY, ANSWERS

with Path("cases.psv").open(encoding="utf8") as file:
    inputs = [[r["reference"], r["claim"], []] for r in csv.DictReader(file, delimiter="|")]
inputs.extend([POLICY, answer, []] for answer in ANSWERS.values())
inputs.extend([
    [POLICY, "Loans last two weeks.", ["Members can borrow up to 4 books."]],
    [POLICY, "Loans last 30 days.", ["Loans last 14 days."]],
    ["Guests can swim.", "Guests can't swim.", []],
    ["We accept cash and cards.", "We accept cash and cards.", []],
    ["Shipping costs $4.99. Tracking is included.", "Shipping costs $9.99 and tracking is included.", []],
    ["If you subscribe, shipping is free and returns are free.", "Returns are free.", []],
    ["", "", []],
    ["Until June 30, shipping is free and returns are free.", "Returns are free.", []],
    ["With a receipt, returns are free and refunds are instant.", "Refunds are instant.", []],
    ["Returns are free. This applies only to members.", "Returns are free.", []],
    ["Returns are free. This only applies to members.", "Returns are free.", []],
    ["Shipping costs $5.", "Shipping costs $5.00.", []],
    ["Fees are $1,000.50.", "Fees are $1000.5.", []],
    ["1. Loans last **14 days**.\n2. Returns are free.", "- Loans last 14 days.\n* Returns are **free**.", []],
    ["We will refund you.", "We won't refund you.", []],
])
script = """
import {check} from './web/rules.mjs'
import {readFileSync} from 'node:fs'
const cases = JSON.parse(readFileSync(0, 'utf8'))
console.log(JSON.stringify(cases.map(args => check(...args))))
"""
output = subprocess.check_output(["node", "--input-type=module", "-e", script],
                                 input=json.dumps(inputs), encoding="utf8")
for (reference, answer, required), result in zip(inputs, json.loads(output), strict=True):
    expected = [asdict(r) for r in check(reference, answer, required=required)]
    if result != expected:
        raise SystemExit(f"{answer!r}: expected {expected}, got {result}")
print(f"Browser and Python agree on {len(inputs)} cases.")
