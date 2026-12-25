# Final test: long notes

Model: qwen3.5:4b. Up to 10 questions per run, difficulty as set per run. Success rate = questions passing every check / ideas tried. A passing question has not been judged by a person; see the questions file for that.

## Result

- FAIL: 39 of 54 ideas tried became a question that passed every check (72%), target 85%
- files at or above 85%: 1 of 4; below: sample_long_history.txt (77%), sample_long_noisy.txt (69%), sample_long_physics.txt (59%)
- questions delivered against the 10 asked for per run: 39 of 40 (fewer is expected when the notes teach fewer ideas than that)
- median seconds per run: 367

## By file

| file | chars | runs | ideas found | tried | delivered | pass rate | seconds (mean) | calls (mean) |
|---|---|---|---|---|---|---|---|---|
| sample_long_chem.txt | 3992 | 1 | 21 | 11 | 10 | 91% | 252 | 68 |
| sample_long_history.txt | 3907 | 1 | 21 | 13 | 10 | 77% | 402 | 100 |
| sample_long_noisy.txt | 3636 | 1 | 13 | 13 | 9 | 69% | 332 | 76 |
| sample_long_physics.txt | 3594 | 1 | 30 | 17 | 10 | 59% | 512 | 117 |

## Why drafts were rejected (all runs)

| check | drafts |
|---|---|
| answer support | 49 |
| hint leak | 10 |
| evaluator | 7 |
| answerable | 4 |
| question leak | 3 |
| leak check (model) | 2 |
| repeat | 1 |

## Every run

| run | file | strategy | ideas | tried | delivered | rate | dropped as duplicate | seconds |
|---|---|---|---|---|---|---|---|---|
| 1 | sample_long_chem.txt | blocks | 21 | 11 | 10 | 91% | 0 | 252 |
| 1 | sample_long_history.txt | blocks | 21 | 13 | 10 | 77% | 0 | 402 |
| 1 | sample_long_noisy.txt | blocks | 13 | 13 | 9 | 69% | 0 | 332 |
| 1 | sample_long_physics.txt | blocks | 30 | 17 | 10 | 59% | 0 | 512 |
