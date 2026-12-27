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
