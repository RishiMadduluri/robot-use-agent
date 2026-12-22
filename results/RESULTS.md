# Results on hidden seeds

All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.


## claude-haiku-5-5

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 4/5 | 80% | 40-100 | - | - | $0.0023 | 1.0 | 1/5 |
| kernel | 4/5 | 80% | 40-100 | - | - | $0.0037 | 7.4 | 0/4 |
| skills | 4/5 | 80% | 40-100 | - | - | $0.0018 | 6.0 | 0/4 |
| tuned | 5/5 | 100% | 100-100 | - | - | $0.0009 | 4.6 | 0/5 |
| verifier | 5/5 | 100% | 100-100 | - | - | $0.0006 | 3.4 | 0/5 |
| rollback | 5/5 | 100% | 100-100 | - | - | $0.0006 | 3.4 | 0/5 |
| full | 5/5 | 100% | 100-100 | - | - | $0.0006 | 3.6 | 0/5 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +0 points | -60 to +60 |
| kernel | skills | +0 points | +0 to +0 |
| skills | tuned | +20 points | +0 to +60 |
| tuned | verifier | +0 points | +0 to +0 |
| verifier | rollback | +0 points | +0 to +0 |
| rollback | full | +0 points | +0 to +0 |
| one_shot | full | +20 points | +0 to +60 |
| skills | full | +20 points | +0 to +60 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 2/3 | 2/2 | - | - |
| kernel | 2/3 | 2/2 | - | - |
| skills | 2/3 | 2/2 | - | - |
| tuned | 3/3 | 2/2 | - | - |
| verifier | 3/3 | 2/2 | - | - |
| rollback | 3/3 | 2/2 | - | - |
| full | 3/3 | 2/2 | - | - |
