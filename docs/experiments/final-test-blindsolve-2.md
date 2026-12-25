# Final test: long notes

Model: qwen3.5:4b. Up to 10 questions per run, difficulty as set per run. Success rate = questions passing every check / ideas tried. A passing question has not been judged by a person; see the questions file for that.

## Result

- FAIL: 75 of 96 ideas tried became a question that passed every check (78%), target 85%
- by run: 75%, 81%
- files at or above 85%: 0 of 4; below: sample_long_chem.txt (83%), sample_long_history.txt (71%), sample_long_noisy.txt (83%), sample_long_physics.txt (77%)
- questions delivered against the 10 asked for per run: 75 of 80 (fewer is expected when the notes teach fewer ideas than that)
- median seconds per run: 302

## By file

| file | chars | runs | ideas found | tried | delivered | pass rate | seconds (mean) | calls (mean) |
|---|---|---|---|---|---|---|---|---|
| sample_long_chem.txt | 3992 | 2 | 31 | 24 | 20 | 83% | 323 | 77 |
| sample_long_history.txt | 3907 | 2 | 19 | 28 | 20 | 71% | 355 | 97 |
| sample_long_noisy.txt | 3636 | 2 | 10 | 18 | 15 | 83% | 210 | 62 |
| sample_long_physics.txt | 3594 | 2 | 34 | 26 | 20 | 77% | 332 | 86 |

## Why drafts were rejected (all runs)

| check | drafts |
|---|---|
| answer support | 93 |
| evaluator | 10 |
| hint leak | 5 |
| answerable | 5 |
| question leak | 4 |
| repeat | 2 |
| format | 1 |
| leak check (model) | 1 |

## Every run

| run | file | strategy | ideas | tried | delivered | rate | dropped as duplicate | seconds |
|---|---|---|---|---|---|---|---|---|
| 1 | sample_long_chem.txt | blocks | 31 | 13 | 10 | 77% | 0 | 378 |
| 1 | sample_long_history.txt | blocks | 19 | 16 | 10 | 62% | 0 | 433 |
| 1 | sample_long_noisy.txt | blocks | 14 | 11 | 10 | 91% | 0 | 243 |
| 1 | sample_long_physics.txt | blocks | 33 | 13 | 10 | 77% | 0 | 337 |
| 2 | sample_long_chem.txt | blocks | 31 | 11 | 10 | 91% | 0 | 267 |
| 2 | sample_long_history.txt | blocks | 19 | 12 | 10 | 83% | 0 | 277 |
| 2 | sample_long_noisy.txt | blocks | 7 | 7 | 5 | 71% | 0 | 178 |
| 2 | sample_long_physics.txt | blocks | 36 | 13 | 10 | 77% | 0 | 327 |
