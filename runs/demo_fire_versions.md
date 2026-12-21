# Demo fire fixtures

| File | Saved | Fireline vs nearest, own wind | Over 64 wind changes (less / same / more burned) | State |
|---|---|---|---|---|
| `demo_fire.json` | 20 Dec 2026, commit c49282e | 43 vs 100 ha, contained minute 530 | 59 / 2 / 3, median 22 ha saved | kept unchanged; does not reproduce |
| `demo_fire_v2.json` | 21 Dec 2026, owner asked for it | 39 vs 100 ha, contained minute 480 | 59 / 1 / 4, median 24 ha saved | what `tests/test_demo.py` compares with |

The same code at c49282e also gives 39 ha on this machine, so no later code change explains the difference. The cause is not
established; a stale compiled engine (I11, since fixed) or a different environment are possibilities. Two full runs of the
current code gave byte-identical files. This fire was chosen to show the difference and is not evidence that Fireline works.
