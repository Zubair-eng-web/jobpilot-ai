# Test Results

Generated: 2026-11-09 03:00

Passed 14 of 14

| Test | Result | Seconds | Last line |
|---|---|---|---|
| tests.test_new_features | PASS | 10.7 | DB access OK |
| tests.test_github_create | PASS | 0.6 | name validation OK |
| tests.test_github_bugscan | PASS | 2.0 | repo validation OK (no network, no Gemini) |
| tests.test_github_private | PASS | 0.6 | validation OK (no network used) |
| tests.test_agent_prompt | PASS | 2.5 | agent prompt OK (no Gemini call used) |
| tests.test_config | PASS | 0.3 | Validate: True |
| tests.test_models | PASS | 10.0 | Applications: 4 |
| tests.test_database | PASS | 6.4 | DB connected: 1 |
| tests.test_duplicate_detector | PASS | 13.6 | After filter: ['Data Analyst @ XYZ Corp'] |
| tests.test_tracker | PASS | 13.7 | - Python Developer / ABC Pvt Ltd / Applied |
| tests.test_human_in_loop | PASS | 16.7 | Result: {'status': 'Done', 'response': '123456'} |
| tests.test_autopilot | PASS | 2.8 | autopilot band       -> (False, 'AUTOPILOT_ENABLED=false') |
| tests.test_platforms | PASS | 0.5 | Rok diya: Domain sahi nahi: https://x.com (jaise r |
| tests.health_check | PASS | 19.6 | 1 cheezein FAIL hain. |

Excluded on purpose (real network or real apply): test_alert_reader (interactive, reads real emails), test_real_apply, test_email_apply,
test_career_apply, and tests that call Gemini heavily (free tier limit).
