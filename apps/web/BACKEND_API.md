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
- `GET /api/users/me`, `PATCH /api/users/me` - profile data.
- `GET/PATCH /api/users/me/preferences` - language, notification sound, volume and wallpaper preferences.

## Security note
Chat Lock is intentionally a placeholder. Real protection requires authenticated server authorization, encrypted storage, key-management design and explicit user verification. A UI toggle alone does not protect messages.
