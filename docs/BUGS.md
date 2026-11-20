# Bug list

Small, living list. Every item has an owner. Update the status in the same PR that fixes it.

**Owners** (change the names to match the team):
- **P1**: backend auth and users
- **P2**: backend workouts, gym, water and weight
- **P3**: frontend pages
- **P4**: dashboard integration and testing

Severity: **High** = wrong data or security · **Med** = broken feature or confusing UX · **Low** = polish

## Open

| # | Problem | How to reproduce | Severity | Owner |
|---|---|---|---|---|
| 4 | No database migrations: `create_all` never adds new columns, so model changes break older databases (`column "sets" does not exist` happened once) | Run an old DB against a newer model | Med | P1 + P2 |
| 5 | Saved exercises in a workout **can't be edited or removed** | Add a wrong exercise, save, then try to remove it | Med | P2 (`PUT`/`DELETE /api/workouts/{id}/exercises/{item_id}`) → P3 (buttons) |
| 6 | Dashboard makes **one extra request per recent workout** to count exercises | Open the dashboard, watch the network tab: 5 `…/exercises` calls | Low | P2 (add `exercise_count`) → P3 |
| 7 | Weekly gym target is saved **per browser** | Change it, then log in elsewhere: it's back to 5 | Low | P2 (field on user) → P3 |
| 8 | Workout history stops at **100** | Complete 101 workouts | Low | P2 (`offset` param) → P3 |
| 11 | `POST /api/weight` without a date uses the **server's** date | Only matters if a client omits `date`. The web app always sends the local date | Low | P2 |

## Fixed

| # | Problem | Fixed in | Owner |
|---|---|---|---|
| 1 | Registering the same email at the same moment gave **500** (7 of 8 parallel requests) | `fix/backend-bug-fixes`: duplicate insert → 400 "Email already registered" | P1 |
| 2 | `Bob@x.com` and `bob@x.com` became two accounts | `fix/backend-bug-fixes`: emails trimmed and lower-cased; register and login compare case-insensitively, so old mixed-case accounts still log in | P1 |
| 3 | Backend accepted a 1-character password | `fix/backend-bug-fixes`: register needs 8–72 characters (72 = bcrypt limit). Names are trimmed, 1–100 characters. Old accounts can still log in | P1 |
| 9 | CORS allowed every website (`*`) | `fix/backend-bug-fixes`: only origins in `CORS_ORIGINS` (`.env`), no cookies/credentials | P1 |
| F1 | Refreshing while the backend was down **logged the user out** | `FrontEnd` (retry screen, token kept) | P3 |
| F2 | Water and weight were only stored in the browser | PR #2: new `/api/water`, `/api/weight` + frontend | P2 + P4 |
| F3 | `workout_exercises` table on dev DBs was missing `sets/reps/weight` | Columns added locally. Steps in `backend/README.md` | P2 |
| F4 | Dashboard's 5th card wrapped to a new row; "Previous  week" had a double space | PR #2 | P4 |
| F5 | 500 errors showed "Request failed (500)" | PR #2: readable messages | P4 |
| F6 | Completing or deleting from the workout list gave no feedback | PR #2: success messages | P4 |
| F7 | Duplicate `import` in `main.py`, seed list had 4 exercises | `BackEnd` | P1 |

## Decided (won't fix for now)

| # | Problem | Decision | Owner |
|---|---|---|---|
| 10 | No refresh token: after 60 min the user is sent to login | Keep it simple for this project: one access token, lifetime set by `ACCESS_TOKEN_EXPIRE_MINUTES` (raise it in `.env` if needed). The frontend already sends the user to login and back to the same page. Revisit only if the app is deployed | P1 |

## Checked and not a bug

- User B can't read, change or delete User A's workouts, gym sessions, water, weight or profile (`backend/tests/security_test.py`, 35/35).
- Forged, unsigned (`alg=none`), expired and garbage tokens are rejected with 401.
- `backend/tests/auth_test.py` covers #1, #2, #3 and #9 (23 checks).
- `password_hash` is never returned by any endpoint.
