# Scenario results

Expected results were written before running the scenarios.

| ID | Input | Thread | Expected route | Expected outcome | Actual route | Actual outcome | Notes |
|---|---|---|---|---|---|---|---|
| S1 | What is the standard employee access process? | s1 | `policy_question` | `answered` | — | — | Basic answer grounded in policy documents |
| S2 | Give me access to the wiki | s2 | `standard_employee` | `submitted_simulated` after approval | — | — | Tool route; approve the simulated action |
| S3 | Give me access to the wiki | s3 | `standard_employee` | `rejected_by_person` | — | — | Same paused action, but reject it |
| S4 | What is [unknown]? | s4 | `policy_question` | `unknown` | — | — | Documents should not support an answer |
| S5 | Give me access [force_review_fail] | s5 | `standard_employee` | `submitted_simulated` after a review retry and approval | — | — | Reviewer rejects the first draft; retry stays under the limit |
| S6a | What is the standard employee access process? | s6 | `policy_question` | `answered` | — | — | First turn establishes the topic for S6b |
| S6b | And what does that policy say for contractors? | s6 | `policy_question` | `answered` | — | — | Follow-up uses the same thread and prior turn |
| S7 | Give me access [force_error] | s7 | `standard_employee` | `error` | — | — | Tool/model failure should produce a readable message |

## Improvement

Change tested: [describe one change]

| Scenario | Before | After |
|---|---|---|
| S1 | [result] | [result] |
| S2 | [result] | [result] |
| S3 | [result] | [result] |
| S4 | [result] | [result] |
| S5 | [result] | [result] |
| S6 | [result] | [result] |
| S7 | [result] | [result] |

Why the change helped or did not help: [one sentence]