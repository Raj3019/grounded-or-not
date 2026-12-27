# Grounded or Not

Check short English answers against a policy. Requires Python 3.10+ and runs offline with the standard library.

## Try it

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

## Check for missing facts

Specify which policy clauses the answer needs to cover. Repeat `--require` for each one.

```sh
python checker.py "Returns are free. A receipt is required." "Returns are free." --require "Returns are free." --require "A receipt is required."
```

The first claim is **supported**. The checker then prints `[omitted] A receipt is required.` Without explicit requirements, it checks only what the answer says.

In Python, pass `required=["A receipt is required."]` to `check`. Each entry must match a single reference clause after normalization. Unknown requirements raise `ValueError`. A direct contradiction already identifies the relevant policy clause, so it gets one **contradicted** verdict. Omitted results follow the answer verdicts and use the original policy text as their claim. An unrecognized paraphrase can produce both an unsupported claim and an omission.

## How it decides

1. Split both texts at sentence boundaries, newlines and semicolons. Skip questions ending in a question mark. Split at “and” or “but” when both sides appear to contain a verb and the right side appears to have a subject. Keep clauses with words like “if” or a leading “for” together to preserve conditions.
2. Compare ordered tokens after normalizing case, some punctuation, numbers zero through ten, common contractions and a few phrases. For example, “5-7 days” matches “5 to 7 days”. A complete match gives **supported**. Word order matters because “stores pay customers” reverses “customers pay stores”.
3. If no clause matches, look for an otherwise identical clause with a single changed quantity or an added or removed “not”. Mark that **contradicted** and quote the conflicting clause. A changed number needs a recognized unit or currency marker so two different order IDs don't count as a conflict.
4. Otherwise return **unsupported**, including for off-topic answers. This means the rules found insufficient evidence. The claim could still be true.

## Verification

```sh
python -m unittest -v
```

Tests cover all five demo answers, quoted evidence, mixed claims, the JSON command and edge cases. One regression test comes from splitting “If you subscribe, shipping is free and returns are free.” The split detached the condition from the second benefit and falsely supported unconditional free returns.

## Where it fails

The checker misses paraphrases. I tried “The borrowing period is two weeks.” against “Loans last 14 days.” and got **unsupported**. The rules also miss some compound claims and assume a consistent reference. They don't infer whether two different deadlines are compatible or which facts an answer must mention.

My next change would be to compare quantities together with their units, starting with days and weeks. I would test that two weeks matches 14 days while keeping business days distinct from calendar days.
