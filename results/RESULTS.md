# Results on hidden seeds

All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.


## claude-haiku-5-5

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 7/32 | 22% | 9-38 | - | - | $0.0104 | 1.0 | 25/32 |
| kernel | 10/32 | 31% | 16-47 | - | - | $0.0125 | 8.4 | 15/25 |
| skills | 22/32 | 69% | 53-84 | - | - | $0.0028 | 6.9 | 5/27 |
| tuned | 28/31 | 90% | 77-100 | - | - | $0.0018 | 6.2 | 2/29 |
| verifier | 29/31 | 94% | 84-100 | - | - | $0.0013 | 5.0 | 0/28 |
| rollback | 27/31 | 87% | 74-97 | - | - | $0.0015 | 5.2 | 0/27 |
| full | 30/31 | 97% | 90-100 | - | - | $0.0016 | 5.4 | 0/27 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +9 points | -9 to +28 |
| kernel | skills | +38 points | +19 to +56 |
| skills | tuned | +19 points | +3 to +35 |
| tuned | verifier | +3 points | +0 to +10 |
| verifier | rollback | -6 points | -16 to +0 |
| rollback | full | +10 points | +0 to +23 |
| one_shot | full | +74 points | +58 to +90 |
| skills | full | +26 points | +10 to +45 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 3/6 | 3/8 | 0/10 | 1/8 |
| kernel | 5/6 | 3/8 | 1/10 | 1/8 |
| skills | 5/6 | 7/8 | 7/10 | 3/8 |
| tuned | 6/6 | 8/8 | 10/10 | 4/7 |
| verifier | 6/6 | 8/8 | 10/10 | 5/7 |
| rollback | 6/6 | 8/8 | 10/10 | 3/7 |
| full | 6/6 | 8/8 | 10/10 | 6/7 |
