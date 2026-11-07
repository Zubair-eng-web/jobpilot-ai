# Test Results

Generated: 2026-11-07 04:59

Passed 13 of 13

| Test | Result | Seconds | Last line |
|---|---|---|---|
| tests.test_new_features | PASS | 11.4 | DB access OK |
| tests.test_github_create | PASS | 0.6 | name validation OK |
| tests.test_github_bugscan | PASS | 1.9 | repo validation OK (no network, no Gemini) |
| tests.test_agent_prompt | PASS | 2.8 | agent prompt OK (no Gemini call used) |
| tests.test_config | PASS | 0.2 | Validate: True |
| tests.test_models | PASS | 10.1 | Applications: 10 |
| tests.test_database | PASS | 6.5 | DB connected: 1 |
| tests.test_duplicate_detector | PASS | 13.7 | After filter: ['Data Analyst @ XYZ Corp'] |
| tests.test_tracker | PASS | 13.4 | - Python Developer / ABC Pvt Ltd / Applied |
| tests.test_human_in_loop | PASS | 17.3 | Result: {'status': 'Done', 'response': '123456'} |
| tests.test_autopilot | PASS | 3.6 | autopilot band       -> (False, 'AUTOPILOT_ENABLED=false') |
| tests.test_platforms | PASS | 0.6 | Rok diya: Domain sahi nahi: https://x.com (jaise r |
| tests.health_check | PASS | 31.2 | 1 cheezein FAIL hain. |

Excluded on purpose (real network or real apply): test_alert_reader (interactive, reads real emails), test_real_apply, test_email_apply,
test_career_apply, and tests that call Gemini heavily (free tier limit).
