# RootTrace — Demo Script (Synthetic Cases)

All demo data is synthetic (`content/demo_cases.json`).

1. **Landing Page (`/`)**: Shows `"Demo data (synthetic)"`, what RootTrace does, and what it does not do.
2. **Questions (`/questions`)**: Lists the 6 draft fraction items (`D01`–`D06`).
3. **Case A (`/questions/D01`)**:
   - Click **"Load a synthetic example"** (loads `1/8` and `"1/8 is greater because 8 is greater than 4."`).
   - Click **"Check my answer"**.
   - Observe: `Not quite.`, highlighted quote `"8 is greater than 4"`, strength `"Seen in your answer and your explanation"`, trace `"No reviewed prerequisite path is available yet."`, and Exercise `E01` (hint on 1st wrong attempt, explanation on correct/2nd attempt).
4. **Case B (Negation)**:
   - Select `1/4` and enter `"A bigger bottom number does not make a fraction bigger."`.
   - Observe: Correct answer, no finding, and `"M01"` under **"How RootTrace decided"** as negated.
5. **Case C (Choice-only)**:
   - Select `1/8` with no explanation.
   - Observe: Pattern check `M01`, notice requesting reasoning, no finding, no exercise.
