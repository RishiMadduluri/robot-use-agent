# Results on hidden seeds

All numbers are simulation. Intervals are 95% bootstrap intervals over (task, seed) cells. Cost is the API list price the CLI reports.


## claude-haiku-5-5

| Harness | Solved | pass@1 | 95% CI | pass^3 | 95% CI | $ per solved | Turns | Wrongly claimed done |
|---|---|---|---|---|---|---|---|---|
| one_shot | 8/36 | 22% | 11-36 | - | - | $0.0098 | 1.0 | 28/36 |
| kernel | 12/35 | 34% | 20-51 | - | - | $0.0111 | 8.3 | 16/28 |
| skills | 26/36 | 72% | 58-86 | - | - | $0.0026 | 6.8 | 5/31 |
| tuned | 34/37 | 92% | 81-100 | - | - | $0.0017 | 6.0 | 2/35 |
| verifier | 34/36 | 94% | 86-100 | - | - | $0.0012 | 4.8 | 0/33 |
| rollback | 32/36 | 89% | 78-97 | - | - | $0.0014 | 5.0 | 0/32 |
| full | 35/36 | 97% | 92-100 | - | - | $0.0015 | 5.2 | 0/32 |

Paired change between rungs (same cells):

| From | To | Change in pass@1 | 95% CI |
|---|---|---|---|
| one_shot | kernel | +11 points | -9 to +31 |
| kernel | skills | +37 points | +20 to +54 |
| skills | tuned | +19 points | +6 to +36 |
| tuned | verifier | +3 points | +0 to +8 |
| verifier | rollback | -6 points | -14 to +0 |
| rollback | full | +8 points | +0 to +17 |
| one_shot | full | +75 points | +61 to +89 |
| skills | full | +25 points | +8 to +42 |

By tier:

| Harness | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| one_shot | 4/9 | 3/9 | 0/10 | 1/8 |
| kernel | 7/9 | 3/8 | 1/10 | 1/8 |
| skills | 8/9 | 8/9 | 7/10 | 3/8 |
| tuned | 9/9 | 10/10 | 10/10 | 5/8 |
| verifier | 9/9 | 9/9 | 10/10 | 6/8 |
| rollback | 9/9 | 9/9 | 10/10 | 4/8 |
| full | 9/9 | 9/9 | 10/10 | 7/8 |
