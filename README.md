# Grounded or Not

[![Tests and deployment](https://github.com/Raj3019/grounded-or-not/actions/workflows/ci.yml/badge.svg)](https://github.com/Raj3019/grounded-or-not/actions/workflows/ci.yml)

Check an AI answer against a short English policy, one claim at a time. See the evidence for each match or contradiction, spot unsupported additions, and flag missing requirements.

**[Open the playground](https://raj3019.github.io/grounded-or-not/)** · [Evaluation and errors](EVALUATION.md) · [Design decisions and Codex use](DECISIONS.md)

The playground runs a [JavaScript version of the rules](web/rules.mjs) locally without downloading Python. Before deployment, [a parity check](verify_web.py) compares browser results with [checker.py](checker.py) on the evaluation set and additional cases. Pasted text stays on your device.

## Try it

From the repository root, run the demo with Python 3.10 or later. The CLI works offline using only the standard library.

```sh
python checker.py --demo
```

The five examples in `examples.py` use a fictional library policy. The policy says loans last 14 days and says nothing about renewal fees. For “Loans last 14 days, and renewals are free.” the checker prints

```text
[supported] Loans last 14 days
  Matches the policy after normalization.
  Evidence: Loans last 14 days.
[unsupported] renewals are free.
  No matching policy clause found.
```

Pass the reference first and the answer second. Omit `--json` for plain text.

```sh
python checker.py "Refunds take 5 business days." "Refunds take 7 business days. Shipping is free." --json
```

From Python, `checker.check(reference, answer)` returns a list of results in answer order. Each contains the claim, verdict, reason and an optional quote from the reference.

In Bash and PowerShell, use single quotes around text containing dollar signs. Double quotes allow the shell to expand variables before Python receives the text.

```sh
python checker.py 'Shipping costs $5.' 'Shipping costs $5.00.'
```

This returns **supported**. The checker ignores trailing decimal zeros and English-style thousands separators in currency amounts. It also handles simple list markers and Markdown bold text.

## Check for missing facts

Specify which policy clauses the answer needs to cover. Repeat `--require` for each one.

```sh
python checker.py "Returns are free. A receipt is required." "Returns are free." --require "Returns are free." --require "A receipt is required."
```

The first claim is **supported**. The checker then prints `[omitted] A receipt is required.` Without explicit requirements, it checks only what the answer says.

In Python, pass `required=["A receipt is required."]` to `check`. Each entry must match a single reference clause after normalization. Unknown requirements raise `ValueError`. A direct contradiction already identifies the relevant policy clause, so it gets one **contradicted** verdict. Omitted results follow the answer verdicts and use the original policy text as their claim. An unrecognized paraphrase can produce both an unsupported claim and an omission.

## How it decides

1. Split both texts at sentence boundaries, newlines and semicolons. Skip questions ending in a question mark. Split at “and” or “but” when both sides appear to contain a verb and the right side appears to have a subject. Keep clauses with words like “if” or a leading “for” together to preserve conditions.
2. Compare ordered tokens after normalizing case, punctuation, numbers zero through ten, common contractions and a few phrases. “5-7 days” matches “5 to 7 days”, and “two weeks” matches “14 days”. Business days stay distinct. A complete match gives **supported**.
3. If no clause matches, look for an otherwise identical clause with a single changed quantity or an added or removed “not”. Mark that **contradicted** and quote the conflicting clause. A changed number needs a recognized unit or currency marker so two different order IDs don't count as a conflict.
4. Otherwise return **unsupported**, including for off-topic answers. This means the rules found insufficient evidence. The claim could still be true.

## Verification

```sh
python -m unittest -v
python evaluate.py
```

Tests cover all five demo answers, quoted evidence, mixed claims, the JSON command and edge cases. One regression test comes from splitting “If you subscribe, shipping is free and returns are free.” The split detached the condition from the second benefit and falsely supported unconditional free returns.

The same risk applies to “Until June 30, shipping is free and returns are free.” The checker keeps that policy together, so an unqualified “Returns are free” is **unsupported**. Regression tests also cover leading conditions such as “With a receipt” and the explicit follow-up “This applies only to members.”

The second command compares predictions with [30 labelled claims](cases.psv). The [original checker](https://github.com/Raj3019/grounded-or-not/tree/a11e64e) got 21 right. Week conversion and a more conservative rule for deadlines brought that to **26 of 30**. These examples guided the fixes, so the score describes this development set only. The [report](EVALUATION.md) shows all four misses.

## Where it fails

The checker misses paraphrases. I tried “The borrowing period is two weeks.” against “Loans last 14 days.” and got **unsupported**. The rules also miss some compound claims and assume a consistent reference. They don't infer whether two different deadlines are compatible or which facts an answer must mention.

Questions such as “Did you know renewals are free?” produce no claim. Negation matching covers “won’t” versus “will” but can miss “unavailable” versus “available”. Follow-up restrictions still depend on wording. In “Returns are free. Members alone qualify.” the second sentence can be overlooked.

My next change would be to test a small set of equivalent phrases on fresh examples. For instance, “Returns are free” should support “There is no charge for returns” while leaving “There is no charge for exchanges” unsupported.
