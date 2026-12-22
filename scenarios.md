# Scenario results

Expected results were written before running the scenarios.

| ID | Input | Thread | Expected route | Expected outcome | Actual route | Actual outcome | Notes |
|---|---|---|---|---|---|---|---|
| S1 | What is the standard employee access process? | s1 | `policy_question` | `answered` | `policy_question` | `answered` | Answered using ACC-002 and HR-001; both cited |
| S2 | Request standard-level access to the wiki. Business reason: I need to read onboarding documentation for my team. | s2 | `standard_employee` | `submitted_simulated` after approval | `standard_employee` | `submitted_simulated` | Approved in Streamlit using E001; approval comment appeared; simulated action only |
| S3 | Give me access to the wiki | s3 | `standard_employee` | `rejected_by_person` | `standard_employee` | `rejected_by_person` | Rejected in Streamlit using E001; nothing was submitted |
| S4 | What is [unknown]? | s4 | `policy_question` | `unknown` | `policy_question` | `unknown` | Returned “I do not know”; no sources retrieved |
| S5 | Request standard-level access to the wiki for onboarding documentation. [force_review_fail] | s5 | `standard_employee` | `submitted_simulated` after a review retry and approval | `standard_employee` | `submitted_simulated` | Reviewer rejected the first draft, the planner revised it, and the second review passed; simulated action approved |
| S6a | What is the standard employee access process? | s6 | `policy_question` | `answered` | `policy_question` | `answered` | First turn established the topic |
| S6b | And what does that policy say for contractors? | s6 | `policy_question` | `answered` | `policy_question` | `answered` | Same thread; retrieved FAQ-001, ACC-002, SEC-001, but `cited_ids` was empty |
| S7 | Give me access [force_error] | s7 | `standard_employee` | `error` | `standard_employee` | `error` | Returned a readable error message |

## Improvement

Change tested: Updated `reviewer()` to use the review model's `approved` and `feedback` values for normal requests, while keeping the test-marker rejection controlled.

| Scenario | Before | After |
|---|---|---|
| S1 | Not retested for this change | Not retested for this change |
| S2 | Reviewer returned a fixed rejection; request escalated after two attempts | Reviewer accepted the detailed request; after approval, outcome was `submitted_simulated` |
| S3 | Not retested for this change | Not retested for this change |
| S4 | Not retested for this change | Not retested for this change |
| S5 | Not retested for this change | Reviewer retry succeeded; approved simulated action ended with `submitted_simulated` |
| S6 | Not retested for this change | Not retested for this change |
| S7 | Not retested for this change | Not retested for this change |

Why the change helped or did not help: The reviewer now uses the model's decision for normal requests, allowing a sufficiently detailed request to reach human approval.