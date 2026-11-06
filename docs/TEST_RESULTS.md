# Test Results

Generated: 2026-11-07 04:22

Passed 13 of 13

| Test | Result | Seconds | Last line |
|---|---|---|---|
| tests.test_new_features | PASS | 7.8 | DB access OK |
| tests.test_github_create | PASS | 0.4 | name validation OK |
| tests.test_github_bugscan | PASS | 1.3 | repo validation OK (no network, no Gemini) |
| tests.test_agent_prompt | PASS | 1.8 | agent prompt OK (no Gemini call used) |
| tests.test_config | PASS | 0.2 | Validate: True |
| tests.test_models | PASS | 7.3 | Applications: 8 |
| tests.test_database | PASS | 5.1 | DB connected: 1 |
| tests.test_duplicate_detector | PASS | 9.9 | After filter: ['Data Analyst @ XYZ Corp'] |
| tests.test_tracker | PASS | 10.6 | - Python Developer / ABC Pvt Ltd / Applied |
| tests.test_human_in_loop | PASS | 12.2 | Result: {'status': 'Done', 'response': '123456'} |
| tests.test_autopilot | PASS | 2.0 | autopilot band       -> (False, 'AUTOPILOT_ENABLED=false') |
| tests.test_platforms | PASS | 0.3 | Rok diya: Domain sahi nahi: https://x.com (jaise r |
| tests.health_check | PASS | 42.4 | 1 cheezein FAIL hain. |

Excluded on purpose (real network or real apply): test_alert_reader (interactive, reads real emails), test_real_apply, test_email_apply,
test_career_apply, and tests that call Gemini heavily (free tier limit).
