# Results on hidden seeds

All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.


## claude-haiku-5-5

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 33/144 | 23% | 15-32 | 4% | 0-10 | $0.0094 | 1.0 | 111/144 |
| kernel | 44/144 | 31% | 21-41 | 12% | 4-23 | $0.0126 | 8.7 | 74/116 |
| skills | 108/144 | 75% | 64-85 | 67% | 52-79 | $0.0025 | 6.7 | 25/131 |
| tuned | 130/144 | 90% | 83-97 | 85% | 75-94 | $0.0018 | 6.1 | 12/137 |
| verifier | 139/144 | 97% | 91-100 | 96% | 90-100 | $0.0013 | 4.7 | 0/137 |
| rollback | 131/144 | 91% | 83-98 | 88% | 77-96 | $0.0014 | 5.2 | 1/130 |
| full | 133/144 | 92% | 85-98 | 88% | 77-96 | $0.0016 | 5.2 | 1/130 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +8 points | -1 to +17 |
| kernel | skills | +44 points | +32 to +58 |
| skills | tuned | +15 points | +6 to +26 |
| tuned | verifier | +6 points | +1 to +12 |
| verifier | rollback | -6 points | -11 to -1 |
| rollback | full | +1 points | -3 to +7 |
| one_shot | full | +69 points | +60 to +78 |
| skills | full | +17 points | +6 to +30 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 12/27 | 8/36 | 7/45 | 6/36 |
| kernel | 20/27 | 12/36 | 7/45 | 5/36 |
| skills | 24/27 | 34/36 | 39/45 | 11/36 |
| tuned | 27/27 | 36/36 | 45/45 | 22/36 |
| verifier | 27/27 | 36/36 | 45/45 | 31/36 |
| rollback | 27/27 | 36/36 | 44/45 | 24/36 |
| full | 27/27 | 36/36 | 44/45 | 26/36 |

## claude-opus-5-6

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 42/48 | 88% | 77-96 | - | - | $0.1313 | 1.0 | 6/48 |
| kernel | 46/48 | 96% | 90-100 | - | - | $0.0981 | 5.3 | 2/48 |
| full | 48/48 | 100% | 93-100 | - | - | $0.0479 | 3.3 | 0/48 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +8 points | +0 to +19 |
| kernel | full | +4 points | +0 to +10 |
| one_shot | full | +12 points | +4 to +23 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 9/9 | 12/12 | 13/15 | 8/12 |
| kernel | 9/9 | 12/12 | 15/15 | 10/12 |
| full | 9/9 | 12/12 | 15/15 | 12/12 |
