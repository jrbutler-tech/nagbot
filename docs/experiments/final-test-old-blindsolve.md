# Final test: long notes

Model: qwen3.5:4b. Up to 10 questions per run, difficulty as set per run. Success rate = questions passing every check / ideas tried. A passing question has not been judged by a person; see the questions file for that.

## Result

- FAIL: 120 of 150 ideas tried became a question that passed every check (80%), target 85%
- by run: 78%, 77%, 85%
- files at or above 85%: 2 of 4; below: sample_long_history.txt (79%), sample_long_physics.txt (71%)
- questions delivered against the 10 asked for per run: 120 of 120 (fewer is expected when the notes teach fewer ideas than that)
- median seconds per run: 304

## By file

| file | chars | runs | ideas found | tried | delivered | pass rate | seconds (mean) | calls (mean) |
|---|---|---|---|---|---|---|---|---|
| sample_long_chem.txt | 3992 | 3 | 31 | 35 | 30 | 86% | 287 | 69 |
| sample_long_history.txt | 3907 | 3 | 21 | 38 | 30 | 79% | 318 | 78 |
| sample_long_noisy.txt | 3636 | 3 | 13 | 35 | 30 | 86% | 258 | 76 |
| sample_long_physics.txt | 3594 | 3 | 33 | 42 | 30 | 71% | 398 | 88 |

## Why drafts were rejected (all runs)

| check | drafts |
|---|---|
| answer support | 145 |
| evaluator | 22 |
| hint leak | 17 |
| repeat | 7 |
| question leak | 6 |
| answerable | 3 |
| leak check (model) | 2 |
| format | 1 |

## Every run

| run | file | strategy | ideas | tried | delivered | rate | dropped as duplicate | seconds |
|---|---|---|---|---|---|---|---|---|
| 1 | sample_long_chem.txt | blocks | 31 | 12 | 10 | 83% | 0 | 291 |
| 1 | sample_long_history.txt | blocks | 23 | 13 | 10 | 77% | 0 | 349 |
| 1 | sample_long_noisy.txt | blocks | 14 | 12 | 10 | 83% | 0 | 281 |
| 1 | sample_long_physics.txt | blocks | 35 | 14 | 10 | 71% | 0 | 389 |
| 2 | sample_long_chem.txt | blocks | 30 | 12 | 10 | 83% | 0 | 318 |
| 2 | sample_long_history.txt | blocks | 21 | 13 | 10 | 77% | 0 | 288 |
| 2 | sample_long_noisy.txt | blocks | 13 | 12 | 10 | 83% | 0 | 250 |
| 2 | sample_long_physics.txt | blocks | 32 | 15 | 10 | 67% | 0 | 411 |
| 3 | sample_long_chem.txt | blocks | 33 | 11 | 10 | 91% | 0 | 252 |
| 3 | sample_long_history.txt | blocks | 19 | 12 | 10 | 83% | 0 | 317 |
| 3 | sample_long_noisy.txt | blocks | 12 | 11 | 10 | 91% | 0 | 243 |
| 3 | sample_long_physics.txt | blocks | 33 | 13 | 10 | 77% | 0 | 394 |
