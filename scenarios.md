# Scenario results

Expected outcomes were written before running the scenarios.

| ID | Input | Thread | Expected route | Expected outcome | Actual route | Actual outcome | Notes |
|---|---|---|---|---|---|---|---|
| S1 | What is the standard employee access process? | s1 | `policy_question` | `answered` | `policy_question` | `answered` | Retrieved ACC-002 and REM-001; cited ACC-002 |
| S2 | Request standard-level access to the wiki. Business reason: I need to read onboarding documentation for my team. | s2 | `standard_employee` | `submitted_simulated` after approval | `standard_employee` | `submitted_simulated` | Approved in Streamlit using E001; approval comment appeared; simulated action only |
| S3 | Give me access to the wiki | s3 | `standard_employee` | `rejected_by_person` | `standard_employee` | `escalated_to_person` | After two reviews, escalated because access level and business reason were missing; human rejection was not reached |
| S4 | What is [unknown]? | s4 | `policy_question` | `unknown` | `policy_question` | `unknown` | Returned “I do not know”; no sources retrieved |
| S5 | Give me access [force_review_fail] | s5 | `standard_employee` | `submitted_simulated` after a review retry and approval | `standard_employee` | `escalated_to_person` | Reviewer retried, but the request still lacked access level and business reason; escalated after two reviews |
| S6a | What is the standard employee access process? | s6 | `policy_question` | `answered` | `policy_question` | `answered` | First turn established the topic; retrieved ACC-002 and REM-001; cited ACC-002 |
| S6b | And what does that policy say for contractors? | s6 | `policy_question` | `answered` | `policy_question` | `answered` | Same thread; retrieved FAQ-001, ACC-002, SEC-001; cited FAQ-001 and ACC-002 |
| S7 | Give me access [force_error] | s7 | `standard_employee` | `error` | `standard_employee` | `error` | Returned a readable error; graph ended at `handle_error` |

## Improvement

Change tested: Updated `reviewer()` to use the review model’s `approved` and `feedback` values for normal requests, while keeping the test-marker rejection controlled.

| Scenario | Before | After |
|---|---|---|
| S1 | Answered; retrieved ACC-002 and HR-001; cited both | Answered; retrieved ACC-002 and REM-001; cited ACC-002 |
| S2 | A detailed access request escalated after fixed reviewer rejections | Detailed request passed review; after human approval, outcome was `submitted_simulated`. The wording differed from the earlier baseline request |
| S3 | Reached human approval; rejected with outcome `rejected_by_person` | Escalated after two reviews because access level and business reason were missing; human rejection was not reached |
| S4 | Returned “I do not know”; no sources retrieved | Returned “I do not know”; outcome `unknown`; no sources retrieved or cited |
| S5 | First draft rejected; retry passed; human approved; outcome `submitted_simulated` | Retry still lacked access level and business reason; escalated after two reviews with outcome `escalated_to_person` |
| S6 | Follow-up answered; `cited_ids` was empty | Follow-up answered; cited FAQ-001 and ACC-002; SEC-001 was retrieved but not cited |
| S7 | Returned a readable error; outcome `error` | Returned a readable error; route `standard_employee`, outcome `error`, path ended at `handle_error` |

Why the change helped or did not help: The reviewer now uses its model decision, allowing detailed requests to pass while incomplete requests receive feedback and escalate at the retry limit; citation changes came from the separate R03 update.