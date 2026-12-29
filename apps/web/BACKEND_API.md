# CircleUp frontend backend API map

This document lists the Spring Boot endpoints needed when the frontend moves from mock data to a real backend. The current frontend uses `src/api/circleUpApi.js` as its API boundary.

## Messaging
- `GET /api/chats` - conversations, unread counts and latest messages.
- `GET /api/chats/{chatId}/messages` - paginated message history.
- `POST /api/chats/{chatId}/messages` - send a message.
- `POST /api/chats/{chatId}/hide` and `/unhide` - organization preferences.
- `GET /api/chats/search?q=...` - global message search.
- `GET /api/chats/{chatId}/media?type=...&q=...` - shared media search.

## Notifications and presence
- `GET /api/notifications` and `POST /api/notifications/{id}/read`.
- `POST /api/notifications/read-all`.
- `GET /api/presence/contacts` - online/offline/last-seen data.
- Use WebSocket/SSE for live messages, notifications and presence updates.

## Media and large uploads
- `POST /api/uploads/init` - create a resumable upload session.
- `PUT /api/uploads/{uploadId}/chunks` - upload chunks for files up to 5 GB.
- `GET /api/uploads/{uploadId}/status` - progress and error status.
- `DELETE /api/uploads/{uploadId}` - cancel upload.
- `GET /api/media/{mediaId}/download` - authenticated download URL.

## Backup
- `POST /api/backups` - create an encrypted backup.
- `GET /api/backups/latest` - backup date/status.
- `POST /api/backups/{backupId}/restore` - restore a user backup.

## Profile and settings
- `GET http://127.0.0.1:9080/users/profile` - current user profile.
- `PUT http://127.0.0.1:9080/users/profile` - update username, bio and avatar URL.
- `GET/PATCH /api/users/me/preferences` - language, notification sound, volume and wallpaper preferences.

The profile response is normalized by `src/api/profileApi.js`. The frontend
expects `username`, `email`, `bio`, `avatarUrl`, and `joinedGroups`.
`PUT /profile` sends:

```json
{
  "username": "Alex Morgan",
  "bio": "A short profile bio",
  "avatar_url": "https://example.com/avatar.jpg"
}
```

Set `VITE_USER_SERVICE_URL` to override the gateway base URL. Set
`VITE_PROFILE_API_MODE=mock` only for local UI development; that mode stores
the profile in localStorage.

### Status page handoff

The reusable `StatusPage` component is presentation-only. The User Service
owner remains responsible for verification processing and for supplying the
result state. The frontend still needs confirmation that direct verification
links can bypass the existing intro screen and reach the expected status
screen in a fresh browser session.

## User registration and authentication

The frontend uses `VITE_USER_SERVICE_URL` for these requests. In development,
the default `/user-service` Vite proxy rewrites to the `/users` APISIX route;
the proxy target defaults to `http://127.0.0.1:9080` and can be overridden with
`USER_SERVICE_PROXY_TARGET`.

- `POST /register` accepts `username`, `email`, `password`, `dob` (ISO date),
  and optional `parent_email`. The service rejects duplicate emails and
  requires a parent/guardian email for users under 18.
- `POST /login` accepts `email` and `password`, returns a bearer access token,
  and rejects unverified accounts with HTTP 403.
- `POST /resend-verification` accepts `email`; the service may return HTTP 429
  when a verification email was sent too recently.
- `POST /logout` requires `Authorization: Bearer <access_token>` and revokes
  that token.
- `GET /profile` and `PUT /profile` require the same bearer authorization.

The browser keeps the access token in tab-scoped session storage, attaches it
to protected User Service requests, and returns to sign-in when it expires or
the service rejects it. The existing User Service issues RS256 JWTs with
`sub`, `jti`, `token_version`, and `exp` claims; the private signing key stays
on the service.

APISIX starts in traditional mode with route configuration provided by etcd.
The checked-in APISIX example contains gateway bootstrap settings, not the
runtime route records. Confirm that deployment's `/users` route and upstream
in APISIX before relying on live gateway behavior. The local `/users/*` runtime
route also allows `OPTIONS` for browser CORS preflight; apply and verify this
method on each environment's existing route rather than creating a new route.

## Email verification

The User Service is available through APISIX at `/users`.
`VITE_USER_SERVICE_URL` controls the frontend API base URL. It defaults to the
same-origin `/user-service` proxy; the Vite development
proxy target is configurable with `USER_SERVICE_PROXY_TARGET` and defaults to
the local APISIX endpoint. Production builds should set
`VITE_USER_SERVICE_URL` to the deployment-provided API base URL.

Set the User Service `FRONTEND_VERIFY_URL` to the frontend status page,
including its hash route. For local development, if Vite runs on port 5174:

```text
FRONTEND_VERIFY_URL=http://localhost:5174/#status-page
```

The email link carries the token in the fragment, e.g.
`http://localhost:5174/#status-page?token=<token>`. Fragments are not sent in
the initial HTTP request. The React page removes the token from browser history
and sends it in a JSON `POST` body to the User Service. This endpoint requires
no JWT.

```http
POST /user-service/verify-email
Content-Type: application/json

{"token":"<verification-token>"}
```

Success response:

```json
{"message":"Email verified successfully"}
```

The legacy `GET /user-service/verify-email?token=...` contract remains
available. New frontend links use `POST` so the verification token is not in
the API request URL; deployments accepting legacy GET requests should redact
query strings from access logs. HTTP 400 with detail `Verification token has
expired` maps to Expired. Other verification errors, including invalid or
already-used tokens, map to Error. Pending is shown while the request is in
progress. When no token is present, `/#status-page` shows the interactive
status-page preview.

Copy `.env.development.example` to a local Vite env file for
development. For deployment, provide `VITE_USER_SERVICE_URL`,
`FRONTEND_VERIFY_URL`, and `CORS_ORIGINS` using the deployment's actual URLs.
`.env.production.example` files contain placeholders only and must be filled
with approved deployment values. No production host is configured here.

Registration uses `POST /register`; its response includes `email_verified`,
`email_sent`, and a message. Login uses `POST /login` and an unverified user
receives HTTP 403 with detail `Email verification pending`. Resend uses
`POST /resend-verification` with `{"email":"..."}` and is rate-limited.

### Password reset

The frontend password recovery page uses the User Service endpoints:

- `POST /forgot-password` with `{"email":"..."}` requests an email link and
  returns the same generic message for registered and unregistered addresses.
- `POST /reset-password` with `{"token":"...","new_password":"..."}` submits
  the new password. Success is shown only after the backend confirmation.

Set `FRONTEND_RESET_URL` to the frontend reset route. For local Vite development
on port 5174:

```text
FRONTEND_RESET_URL=http://localhost:5174/#reset-password
```

The service appends the token to that URL. The frontend reads the token from the
fragment, removes it from browser history, and sends it in the JSON body.
Reset links expire after 15 minutes.

### Integration status and acceptance

Review updated 2026-12-26. Confirmed:

- User Service health is healthy; Swagger exposes `/verify-email` and
  `/resend-verification`; the verification migration has been applied.
- A test verification email was delivered, opened, and completed through the
  direct User Service API. The database showed `email_verified = true` and the
  verification token and expiry were cleared. This test did not use the React
  page.
- The React page called the live API through the Vite proxy and displayed Error
  for a live invalid-token response.
- New email links place the token in the URL fragment; React removes it from
  browser history and sends verification tokens in a JSON POST body. The
  legacy GET endpoint remains available for compatibility. The in-flight
  request cache drops each raw token when its request settles.
- Direct `#status-page` navigation bypasses the intro in the current frontend
  branch. The tested frontend is at `http://localhost:5174/#status-page`;
  port 5173 is occupied by a different Vite process. Without a `token` query
  parameter this opens the interactive preview, which defaults to Success and
  does not call the verification API; this is not evidence of verification.
- Frontend review reported responsive layout and keyboard navigation working,
  while also identifying the contrast and screen-reader items addressed below.
  The layout/keyboard review has not been independently retested here.

Test record:

| Date | Browser/client | Check | Result |
| --- | --- | --- | --- |
| 2026-12-26 | Manual browser; engine not recorded | Delivered email opened the direct User Service verification API | Pass; email delivery was confirmed, and the database showed verified status and cleared token. Not a React test. |
| 2026-12-26 | VS Code integrated browser; engine not reported | React status page handled a live invalid-token response through the Vite proxy | Pass; API returned HTTP 400 and React displayed Error. |
| 2026-12-26 | VS Code integrated browser; mocked API responses | Success and Expired status rendering | Pass for simulated responses only. |
| 2026-12-26 (12:47 +05:30) | VS Code default browser (user-reported) | User reports opening the verification email and seeing React Success | Pass; a database check after the report showed `email_verified = true`, with verification token and expiry cleared. The actual email-link page was not directly visible in the shared browser. |
| 2026-12-26 | Local Vite proxy | Dummy invalid token request to `/user-service/verify-email` | Pass; proxy reached User Service and returned HTTP 400. This confirms routing, not a valid-token verification. |
| 2026-12-26 | Integrated browser | Opened `http://localhost:5174/#status-page` without an email token | Preview controls displayed with Success selected by default; not an email verification. The later token-link check is recorded separately above. |
| 2026-12-26 | Updated User Service source in isolated process | OpenAPI route check and POST with a dummy invalid token | Pass; GET and POST are registered, and POST returned HTTP 400. No real token was used. |
| 2026-12-26 (13:15 +05:30) | Rebuilt local User Service via APISIX | OpenAPI methods and POST with a dummy invalid token | Pass; direct OpenAPI lists GET and POST, and APISIX POST returns HTTP 400 for the invalid dummy token rather than HTTP 405. No real token was used. |
| 2026-12-26 (15:57 +05:30) | Local Vite at `127.0.0.1:5174` and APISIX | Frontend availability, proxy POST, invalid-token React state, and token cleanup | Pass; Vite returned HTTP 200, proxy POST returned HTTP 400 for a dummy token, React displayed an accessible error alert, and the token was removed from the URL on page load. |
| 2026-12-26 (16:01 +05:30) | Local browser with mocked verification response | Same-tab preview-to-token route transition and success rendering | Pass; React left preview mode, displayed the success status, and removed the dummy token from the URL. Mocked response; not a real token verification. |
| 2026-12-26 (16:07 +05:30) | Local browser and rebuilt service | Same-tab route, invalid-token response, alert semantics, and heading focus | Pass; dummy invalid token returned HTTP 400, React displayed the error alert, removed the token from browser history, hid preview controls, and focused the status heading. No real token was used. |

Pending acceptance and blockers:

- **User Service owner:** No separate confirmation from the service owner is recorded; no teammate messaging channel is available. The technical email-to-React check passed based on the user's browser report and persisted database state.
- **Frontend validation:** Keyboard focus and activation were checked in the browser, and automated accessibility tests cover status text/roles. Screen-reader announcement behavior still needs manual NVDA/VoiceOver validation.
- **Valid-token flow on the rebuilt service:** Not re-run through React; the earlier successful email-to-React test predates the POST/fragment changes. Existing endpoint unit tests cover valid token persistence/clearing, but do not replace a fresh email-link pass through the rebuilt service.
- **Production configuration:** Set exact approved `VITE_USER_SERVICE_URL`, `FRONTEND_VERIFY_URL`, and `CORS_ORIGINS` values before deployment. The service rejects wildcard CORS origins; the current local environment uses localhost defaults.
- **Frontend owner:** The primary-button gradient now has white-text contrast ratios of 8.24:1 and 6.45:1 at its endpoints, and status text uses a polite, atomic live region. Lint/build pass. Manually validate screen-reader announcements and recheck contrast/keyboard behavior on target browsers.
- **Deployment owner:** Configure `FRONTEND_VERIFY_URL` and `VITE_USER_SERVICE_URL` for the actual reachable frontend/API in each environment. Port 5173 is occupied locally; the active test app and local verification URL use 5174.
- **APISIX owner:** The local `apisix/config.yaml` contains an admin credential but is ignored by Git and is not tracked in the current repository. Keep it out of source control; if it is shared or has been exposed, rotate it through the deployment's approved secret-management process. No credential value is recorded here.

## Group Service

The frontend reads `VITE_GROUP_SERVICE_URL` and uses the mock Group Service
implementation when that variable is not set. The following routes are the
frontend integration contract and should be confirmed by the Group Service
team before production use.

- `GET /api/groups` - joined groups.
- `GET /api/groups/{groupId}` - group overview, members, settings and invitations.
- `POST /api/groups` - create a group.
- `PATCH /api/groups/{groupId}` - edit group details/settings.
- `DELETE /api/groups/{groupId}` - delete a group.
- `PATCH /api/groups/{groupId}/members/{memberId}/role` - change a member role.
- `DELETE /api/groups/{groupId}/members/{memberId}` - remove a member.
- `POST /api/groups/{groupId}/leave` - leave a group.
- `GET /api/users/search?q=...` - search registered users.
- `POST /api/groups/{groupId}/invitations` - create a group invitation.
- `POST /api/group-invitations/{invitationId}/cancel` - cancel an invitation.
- `GET /api/users/me/group-invitations` - personal invitation list.
- `POST /api/group-invitations/{invitationId}/response` - accept or decline.
- `GET /api/users/me/parent-approval` - parent approval status.

### Group JSON fields

The frontend expects:

```json
{
  "id": "g-1",
  "name": "Weekend Friends",
  "description": "Trips and dinners",
  "picture": null,
  "capacity": 12,
  "settings": {
    "membersCanInvite": true,
    "membersCanLeave": true,
    "membersCanEdit": false
  },
  "members": [
    { "id": "u-1", "name": "Alex Morgan", "role": "OWNER", "status": "ACTIVE" }
  ],
  "invitations": [
    {
      "id": "i-1",
      "userId": "u-2",
      "userName": "Asha Patel",
      "status": "PENDING",
      "expiresAt": "2026-12-30T09:00:00Z"
    }
  ]
}
```

Create/edit requests use `name`, `description`, `picture`, `capacity`, and
`settings`. Role requests use `{ "role": "OWNER" | "MEMBER" }`. Invitation
responses use `{ "status": "ACCEPTED" | "DECLINED" }`.

Parent approval responses use `status`, `action`, `groupName`, `expiresAt`,
and optional `approvalUrl`. Supported status values are `PENDING`, `APPROVED`,
`DECLINED`, and `EXPIRED`.

## Security note
Chat Lock is intentionally a placeholder. Real protection requires authenticated server authorization, encrypted storage, key-management design and explicit user verification. A UI toggle alone does not protect messages.
