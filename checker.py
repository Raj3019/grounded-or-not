"""Conservative claim matching for short English policies."""

import argparse
import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Result:
    claim: str
    verdict: str
    reason: str
    evidence: str | None = None


# Require a new subject and a recognizable verb after a conjunction.
VERB = re.compile(
    r"\b(is|are|can|cannot|may|must|will|lasts?|takes?|costs?|has|have|accepts?)\b", re.I
)
JOIN = re.compile(r",?\s+(?:and|but)\s+", re.I)
NUMBERS = {word: str(i) for i, word in enumerate(
    "zero one two three four five six seven eight nine ten".split()
)}


def clauses(text):
    text = re.sub(r"^[ \t]*(?:[-*+\u2022]|\d+[.)])[ \t]+", "", text, flags=re.M)
    # Keep explicit follow-up restrictions attached to their original offer.
    boundary = r"(?<=[.!?])(?!\s+(?:this|that|it) (?:applies only|only applies)\b)\s+|[;\n]+"
    for sentence in re.split(boundary, text, flags=re.I):
        sentence = sentence.strip()
        if not sentence or sentence.endswith("?"):
            continue
        # A condition could apply to both halves. Keep its scope intact.
        condition = r"^(for|until|with|during|after|before)\b|\b(if|unless|when|provided|only)\b"
        if re.search(condition, sentence.replace("**", ""), re.I):
            yield sentence
            continue
        start = 0
        for join in JOIN.finditer(sentence):
            left = sentence[start:join.start()]
            right = JOIN.split(sentence[join.end():], maxsplit=1)[0]
            verb = VERB.search(right)
            if VERB.search(left) and verb and verb.start() > 0:
                yield left
                start = join.end()
        yield sentence[start:]


def normalize(text):
    text = text.casefold().replace("\u2019", "'").replace("**", "")
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"\b(?:cannot|can't)\b", "can not", text)
    text = re.sub(r"\b(is|are|do)n't\b", r"\1 not", text)
    text = re.sub(r"\bdo not\b", "not", text)
    text = re.sub(r"(?<=\d)\s*(?:[-\u2013]|to)\s*(?=\d)", " to ", text)
    text = re.sub(r"\bat most\b", "up to", text)
    text = re.sub(r"\bmay(?=\s+(borrow|return|use|request|cancel)\b)", "can", text)
    # Retain units, currency, signs and token order.
    words = re.findall(r"\d+(?:[.,]\d+)*|\w+|[^\s.,!?;:]", text)
    words = [NUMBERS.get(word, word) for word in words]
    # Compare amounts as strings so decimal precision is never rounded.
    for i, word in enumerate(words):
        if i and words[i-1] in {"$", "\u00a3", "\u20ac", "\u20b9"}:
            if re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?", word):
                amount = word.replace(",", "")
                words[i] = amount.rstrip("0").rstrip(".") if "." in amount else amount
    for i, unit in enumerate(words):
        if unit not in {"week", "weeks"} or not i or not re.fullmatch(r"\d{1,6}", words[i-1]):
            continue
        # Avoid converting only half of a range or decimal quantity.
        if i >= 2 and words[i-2] in {"to", "and", "or", "between"}:
            continue
        words[i-1:i+1] = [str(7 * int(words[i-1])), "days"]
    return tuple(words)


def is_quantity(words, index):
    """Require a unit or currency marker so order IDs don't imply conflicts."""
    before = words[index - 1] if index else ""
    after = words[index + 1] if index + 1 < len(words) else ""
    return before in {"$", "\u00a3", "\u20ac", "\u20b9"} or after in {
        "%", "day", "days", "business", "hours", "hour", "weeks", "week",
        "months", "month", "years", "year", "minutes", "items", "books", "dollars",
    }


def conflict(left, right):
    """Only flag a conflict when the rest of both clauses agrees."""
    if len(left) != len(right):
        longer, shorter = sorted((left, right), key=len, reverse=True)
        if longer.count("not") == 1 and "not" not in shorter:
            if tuple(w for w in longer if w != "not") == shorter:
                return "One statement negates the other."
    else:
        changes = [i for i, pair in enumerate(zip(left, right)) if pair[0] != pair[1]]
        if len(changes) == 1:
            index = changes[0]
            actual, expected = left[index], right[index]
            if "within" in left or "to" in left[max(0, index-1):index+2] and "up" not in left:
                return None
            if is_quantity(left, index) and all(
                re.fullmatch(r"\d+(?:\.\d+)?", value) for value in (actual, expected)
            ):
                return f"Quantities differ after normalization ({expected} in policy, {actual} in answer)."
    return None


def evaluate(claim, sources):
    words = normalize(claim)
    if words and words in sources:
        return Result(claim, "supported", "Matches the policy after normalization.",
                      sources[words])
    for source, quote in sources.items():
        reason = conflict(words, source)
        if reason:
            return Result(claim, "contradicted", reason, quote)
    return Result(claim, "unsupported", "No matching policy clause found.")


def check(reference: str, answer: str, *, required: Iterable[str] = ()) -> list[Result]:
    """Return answer verdicts in order, followed by unaddressed required facts."""
    sources = {normalize(part): part for part in clauses(reference)}
    results = [evaluate(claim, sources) for claim in clauses(answer)]
    # A direct contradiction already identifies the policy fact in its evidence.
    addressed = {result.evidence for result in results if result.evidence}
    for fact in required:
        key = normalize(fact)
        if not key or fact.strip().endswith("?") or key not in sources:
            raise ValueError(f"Expected one policy clause for --require, got {fact!r}")
        quote = sources[key]
        if quote not in addressed:
            results.append(Result(quote, "omitted", "Required policy fact missing from the answer."))
            addressed.add(quote)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", nargs="?")
    parser.add_argument("answer", nargs="?")
    parser.add_argument("--demo", action="store_true", help="run the library examples")
    parser.add_argument("--json", action="store_true", help="print structured results")
    parser.add_argument("--require", action="append", default=[], metavar="FACT",
                        help="flag an omitted policy clause (repeat for multiple facts)")
    args = parser.parse_args()
    if args.demo:
        if args.reference is not None or args.json or args.require:
            parser.error("use --demo on its own")
        from examples import ANSWERS, POLICY

        print(f"Policy: {POLICY}")
        for title, answer in ANSWERS.items():
            print(f"\n{title}: {answer}")
            report(check(POLICY, answer))
        print("\nRequired fact: Loans last 14 days.\nAnswer: Members can borrow up to 4 books.")
        report(check(POLICY, "Members can borrow up to 4 books.", required=["Loans last 14 days."]))
    elif not (args.reference or "").strip() or args.answer is None:
        parser.error("supply a reference and an answer, or use --demo")
    else:
        if not args.answer.strip() and not args.require:
            parser.error("supply an answer or specify required facts")
        try:
            results = check(args.reference, args.answer, required=args.require)
        except ValueError as error:
            parser.error(str(error))
        if args.json:
            print(json.dumps([asdict(r) for r in results], indent=2))
        else:
            report(results)


def report(results):
    if not results:
        print("No claims detected.")
    for result in results:
        print(f"[{result.verdict}] {result.claim}")
        print(f"  {result.reason}")
        if result.evidence:
            print(f"  Evidence: {result.evidence}")


if __name__ == "__main__":
    main()
