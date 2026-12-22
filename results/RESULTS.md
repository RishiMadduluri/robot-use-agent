# Results on hidden seeds

All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.


## claude-haiku-5-5

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 12/48 | 25% | 15-38 | - | - | $0.0087 | 1.0 | 36/48 |
| kernel | 15/48 | 31% | 19-46 | - | - | $0.0125 | 8.5 | 23/37 |
| skills | 35/48 | 73% | 60-85 | - | - | $0.0026 | 6.8 | 7/42 |
| tuned | 44/48 | 92% | 83-98 | - | - | $0.0017 | 6.1 | 3/45 |
| verifier | 46/48 | 96% | 90-100 | - | - | $0.0013 | 4.9 | 0/44 |
| rollback | 43/48 | 90% | 81-98 | - | - | $0.0014 | 5.1 | 1/44 |
| full | 46/48 | 96% | 90-100 | - | - | $0.0016 | 5.4 | 0/43 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +6 points | -8 to +21 |
| kernel | skills | +42 points | +27 to +56 |
| skills | tuned | +19 points | +6 to +31 |
| tuned | verifier | +4 points | +0 to +10 |
| verifier | rollback | -6 points | -15 to +0 |
| rollback | full | +6 points | +0 to +15 |
| one_shot | full | +71 points | +58 to +83 |
| skills | full | +23 points | +8 to +38 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 4/9 | 4/12 | 2/15 | 2/12 |
| kernel | 7/9 | 5/12 | 2/15 | 1/12 |
| skills | 8/9 | 11/12 | 12/15 | 4/12 |
| tuned | 9/9 | 12/12 | 15/15 | 8/12 |
| verifier | 9/9 | 12/12 | 15/15 | 10/12 |
| rollback | 9/9 | 12/12 | 15/15 | 7/12 |
| full | 9/9 | 12/12 | 15/15 | 10/12 |
