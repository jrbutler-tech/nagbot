# Final test: long notes

Model: qwen3.5:4b. Up to 10 questions per run, difficulty as set per run. Success rate = questions passing every check / ideas tried. A passing question has not been judged by a person; see the questions file for that.

## Result

- PASS: 220 of 251 ideas tried became a question that passed every check (88%), target 85%
- by run: 89%, 87%
- files at or above 85%: 7 of 11; below: sample_long_history.txt (77%), sample_long_noisy.txt (80%), sample_long_noisy_big.txt (83%), sample_long_multisubject.txt (83%)
- questions delivered against the 10 asked for per run: 220 of 220 (fewer is expected when the notes teach fewer ideas than that)
- median seconds per run: 309

## By file

| file | chars | runs | ideas found | tried | delivered | pass rate | seconds (mean) | calls (mean) |
|---|---|---|---|---|---|---|---|---|
| sample_long.txt | 6359 | 2 | 48 | 22 | 20 | 91% | 285 | 63 |
| sample_long_mixed.txt | 9769 | 2 | 62 | 20 | 20 | 100% | 327 | 66 |
| sample_long_history.txt | 3907 | 2 | 24 | 26 | 20 | 77% | 321 | 78 |
| sample_long_chem.txt | 3992 | 2 | 32 | 21 | 20 | 95% | 242 | 58 |
| sample_long_repeated.txt | 4778 | 2 | 22 | 23 | 20 | 87% | 296 | 72 |
| sample_long_noisy.txt | 3636 | 2 | 14 | 25 | 20 | 80% | 285 | 86 |
| sample_long_noisy_big.txt | 11297 | 2 | 63 | 24 | 20 | 83% | 387 | 78 |
| sample_long_outline.txt | 2552 | 2 | 15 | 22 | 20 | 91% | 245 | 72 |
| sample_long_pdf.txt | 10018 | 2 | 64 | 22 | 20 | 91% | 343 | 76 |
| sample_long_physics.txt | 3594 | 2 | 34 | 22 | 20 | 91% | 292 | 72 |
| sample_long_multisubject.txt | 17861 | 2 | 128 | 24 | 20 | 83% | 547 | 86 |

## Why drafts were rejected (all runs)

| check | drafts |
|---|---|
| answer support | 153 |
| evaluator | 33 |
| hint leak | 18 |
| question leak | 9 |
| answerable | 6 |
| leak check (model) | 5 |
| repeat | 4 |
| format | 3 |

## Every run

| run | file | strategy | ideas | tried | delivered | rate | dropped as duplicate | seconds |
|---|---|---|---|---|---|---|---|---|
| 1 | sample_long.txt | repair | 48 | 10 | 10 | 100% | 0 | 274 |
| 1 | sample_long_mixed.txt | repair | 60 | 10 | 10 | 100% | 0 | 305 |
| 1 | sample_long_history.txt | blocks | 19 | 12 | 10 | 83% | 0 | 294 |
| 1 | sample_long_chem.txt | blocks | 32 | 10 | 10 | 100% | 0 | 229 |
| 1 | sample_long_repeated.txt | blocks | 26 | 13 | 10 | 77% | 0 | 344 |
| 1 | sample_long_noisy.txt | blocks | 13 | 11 | 10 | 91% | 0 | 242 |
| 1 | sample_long_noisy_big.txt | repair | 61 | 12 | 10 | 83% | 0 | 415 |
| 1 | sample_long_outline.txt | blocks | 13 | 11 | 10 | 91% | 0 | 279 |
| 1 | sample_long_pdf.txt | repair | 63 | 12 | 10 | 83% | 0 | 374 |
| 1 | sample_long_physics.txt | blocks | 33 | 10 | 10 | 100% | 0 | 244 |
| 1 | sample_long_multisubject.txt | repair | 123 | 13 | 10 | 77% | 0 | 573 |
| 2 | sample_long.txt | repair | 48 | 12 | 10 | 83% | 0 | 296 |
| 2 | sample_long_mixed.txt | repair | 65 | 10 | 10 | 100% | 0 | 349 |
| 2 | sample_long_history.txt | blocks | 28 | 14 | 10 | 71% | 0 | 348 |
| 2 | sample_long_chem.txt | blocks | 32 | 11 | 10 | 91% | 0 | 255 |
| 2 | sample_long_repeated.txt | blocks | 19 | 10 | 10 | 100% | 0 | 249 |
| 2 | sample_long_noisy.txt | blocks | 14 | 14 | 10 | 71% | 0 | 329 |
| 2 | sample_long_noisy_big.txt | repair | 65 | 12 | 10 | 83% | 0 | 359 |
| 2 | sample_long_outline.txt | blocks | 17 | 11 | 10 | 91% | 0 | 210 |
| 2 | sample_long_pdf.txt | repair | 64 | 10 | 10 | 100% | 0 | 313 |
| 2 | sample_long_physics.txt | blocks | 35 | 12 | 10 | 83% | 0 | 341 |
| 2 | sample_long_multisubject.txt | repair | 133 | 11 | 10 | 91% | 0 | 521 |
