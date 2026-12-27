# Design decisions

## Why use rules?

I wanted a reviewer to run one command offline and inspect the exact clause behind each verdict. A local language model would add a download and could handle more varied wording. I chose the standard library and made the missed paraphrases visible in the [evaluation](EVALUATION.md). The first playground ran Python through Pyodide. A reviewer could be waiting over a minute for the runtime, so I switched the demo to small local JavaScript rules. Maintaining two implementations risks drift. CI compares their outputs on 50 cases before publishing, though they may still differ on untested inputs.

## What counts as a mistake?

“Within 48 hours” permits a response in 24 hours. It doesn't guarantee one. The original checker called a 24-hour guarantee a contradiction because the numbers differed. The current rule returns **unsupported** for that case. It still can't reason about every possible deadline.

Omissions depend on the customer’s question. A refund policy might also explain shipping, but a reply about refunds needn't quote both sections. The caller chooses the required facts. A direct contradiction already shows the relevant policy quote, so the checker reports it once.

## How I used Codex

I asked Codex to compare approaches, implement the CLI and tests, and stress-test the rules. I chose the dependency-free approach, ran the demo and tests locally, and reviewed the results. Codex also helped build the browser demo and the [labelled examples](cases.psv). Those examples helped identify errors during development, so a fresh set would be needed to estimate performance on new policies.
