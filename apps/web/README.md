# CircleUp frontend

CircleUp is a React + Vite frontend with a light-purple interface and a
preserved intro animation.

## Run

```powershell
cd "C:\project(1)\circle up\Circle-up-\apps\web"
npm install
npm run dev
```

Open the host shown by Vite, normally `http://localhost:5173`.

## Main components

- `Dashboard.jsx` chooses the current route and renders the matching page.
- `components/AppShell.jsx` owns the sidebar, top bar, navigation, and profile
  avatar.
- `pages/GroupPages.jsx` contains My Groups, group details, member controls,
  invitations, settings, personal invitations, and parent approval.
- `api/groupServiceApi.js` is the group API boundary. Without
  `VITE_GROUP_SERVICE_URL`, it uses localStorage-backed mock data.
- `api/profileApi.js` calls `GET /profile` and `PUT /profile` through the
  User Service gateway. Use `VITE_PROFILE_API_MODE=mock` for local profile
  development.
- `api/userServiceApi.js` connects registration, login, email verification,
  logout, and authenticated User Service requests through the configured
  gateway base URL.
- `data/mockData.js` supplies demo groups, users, invitations, and approval
  status for the non-authentication demo features. Access to the dashboard
  requires a valid User Service access token.
- `App.css` contains the shared CircleUp theme and responsive styles.

To use a Group Service server, set:

```powershell
$env:VITE_GROUP_SERVICE_URL="http://localhost:8080"
npm run dev
```

The endpoint contract is documented in `BACKEND_API.md`.
