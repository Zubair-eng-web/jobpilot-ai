# Test Results

Generated: 2026-11-17 02:14

Passed 20 of 20

| Test | Result | Seconds | Last line |
|---|---|---|---|
| tests.test_new_features | PASS | 11.4 | DB access OK |
| tests.test_github_create | PASS | 0.6 | name validation OK |
| tests.test_api | PASS | 39.6 | api OK (read-only endpoints, login, cookie auth) |
| tests.test_api_phase3 | PASS | 28.0 | phase 3 api OK (job detail, 404, filters) |
| tests.test_github_bugscan | PASS | 1.4 | repo validation OK (no network, no Gemini) |
| tests.test_github_private | PASS | 0.7 | validation OK (no network used) |
| tests.test_agent_prompt | PASS | 3.0 | agent prompt OK (no Gemini call used) |
| tests.test_config | PASS | 0.2 | Validate: True |
| tests.test_models | PASS | 10.3 | Applications: 5 |
| tests.test_database | PASS | 7.2 | DB connected: 1 |
| tests.test_duplicate_detector | PASS | 14.6 | After filter: ['Data Analyst @ XYZ Corp'] |
| tests.test_tracker | PASS | 14.1 | - Full Stack Developer (Remote) / Unknown / Interview |
| tests.test_human_in_loop | PASS | 29.5 | Result: {'status': 'Done', 'response': '123456'} |
| tests.test_autopilot | PASS | 6.7 | autopilot band       -> (False, 'AUTOPILOT_ENABLED=false') |
| tests.test_platforms | PASS | 0.8 | Rok diya: Domain sahi nahi: https://x.com (jaise r |
| tests.test_account_api | PASS | 14.6 | Phase 8 API checks passed (no key saved, no external call). |
| tests.test_ops_api | PASS | 18.8 | Phase 7 API checks passed (no external service was called). |
| tests.test_approvals_api | PASS | 56.8 | [OK] test data cleaned |
| tests.test_phase6b_api | PASS | 15.1 | Phase 6 follow-up checks passed (nothing sent). |
| tests.health_check | PASS | 23.0 | Sab theek hai! |

Excluded on purpose (real network or real apply): test_alert_reader (interactive, reads real emails), test_real_apply, test_email_apply,
test_career_apply, and tests that call Gemini heavily (free tier limit), including test_chat_api and test_phase5_api (run them by hand).
