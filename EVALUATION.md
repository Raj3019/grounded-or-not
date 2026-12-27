# Evaluation

**26 of 30 correct** on [hand-labelled cases](cases.psv).
These examples guided development. They measure these specific rules, not accuracy on unseen answers.
Each row tests one claim. The unit tests cover splitting and omissions separately.

| Expected / predicted | Supported | Contradicted | Unsupported | Split error |
|---|---:|---:|---:|---:|
| supported | 7 | 0 | 3 | 0 |
| contradicted | 0 | 9 | 1 | 0 |
| unsupported | 0 | 0 | 10 | 0 |

## Errors

| Topic | Claim | Expected | Actual |
|---|---|---|---|
| Refunds | There is no charge for returns. | supported | unsupported |
| Subscriptions | Trials last thirty days. | supported | unsupported |
| Support | Support is available around the clock. | supported | unsupported |
| Support | Support is unavailable on weekends. | contradicted | unsupported |

Reproduce with `python evaluate.py`.
