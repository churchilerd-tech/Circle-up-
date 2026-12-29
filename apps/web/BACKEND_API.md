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
  "avatarUrl": "https://example.com/avatar.jpg"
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
