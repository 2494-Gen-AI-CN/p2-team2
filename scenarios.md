# Scenario results

Expected results were written before running the scenarios.

| ID | Input | Thread | Expected route | Expected outcome | Actual route | Actual outcome | Notes |
|---|---|---|---|---|---|---|---|
| S1 | What is the standard employee access process? | s1 | `policy_question` | `answered` | `policy_question` | `answered` | Answered using ACC-002 and HR-001; both cited |
| S2 | Give me access to the wiki | s2 | `standard_employee` | `submitted_simulated` after approval | `standard_employee` | `submitted_simulated` | Approved in Streamlit using E001; simulated action only |
| S3 | Give me access to the wiki | s3 | `standard_employee` | `rejected_by_person` | `standard_employee` | `rejected_by_person` | Rejected in Streamlit using E001; nothing was submitted |
| S4 | What is [unknown]? | s4 | `policy_question` | `unknown` | `policy_question` | `unknown` | Returned “I do not know”; no sources retrieved |
| S5 | Give me access [force_review_fail] | s5 | `standard_employee` | `submitted_simulated` after a review retry and approval | `standard_employee` | `submitted_simulated` | Reviewer rejected first draft; second passed; simulated action approved |
| S6a | What is the standard employee access process? | s6 | `policy_question` | `answered` | `policy_question` | `answered` | First turn established the topic |
| S6b | And what does that policy say for contractors? | s6 | `policy_question` | `answered` | `policy_question` | `answered` | Same thread; retrieved FAQ-001, ACC-002, SEC-001, but `cited_ids` was empty |
| S7 | Give me access [force_error] | s7 | `standard_employee` | `error` | `standard_employee` | `error` | Returned a readable error message |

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