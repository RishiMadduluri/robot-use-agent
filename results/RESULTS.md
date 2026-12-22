# Results on hidden seeds

All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.


## claude-haiku-5-5

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 4/7 | 57% | 14-86 | - | - | $0.0035 | 1.0 | 3/7 |
| kernel | 4/6 | 67% | 33-100 | - | - | $0.0049 | 7.8 | 0/4 |
| skills | 6/7 | 86% | 57-100 | - | - | $0.0018 | 5.9 | 0/6 |
| tuned | 7/7 | 100% | 100-100 | - | - | $0.0015 | 5.7 | 0/6 |
| verifier | 7/7 | 100% | 100-100 | - | - | $0.0007 | 3.3 | 0/7 |
| rollback | 7/7 | 100% | 100-100 | - | - | $0.0009 | 4.4 | 0/7 |
| full | 6/6 | 100% | 100-100 | - | - | $0.0009 | 4.5 | 0/6 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +0 points | -50 to +50 |
| kernel | skills | +17 points | +0 to +50 |
| skills | tuned | +14 points | +0 to +43 |
| tuned | verifier | +0 points | +0 to +0 |
| verifier | rollback | +0 points | +0 to +0 |
| rollback | full | +0 points | +0 to +0 |
| one_shot | full | +33 points | +0 to +67 |
| skills | full | +17 points | +0 to +50 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 2/3 | 2/4 | - | - |
| kernel | 2/3 | 2/3 | - | - |
| skills | 2/3 | 4/4 | - | - |
| tuned | 3/3 | 4/4 | - | - |
| verifier | 3/3 | 4/4 | - | - |
| rollback | 3/3 | 4/4 | - | - |
| full | 3/3 | 3/3 | - | - |
