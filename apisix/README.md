# CircleUp APISIX integration

## Routes

APISIX uses etcd-backed routing. The route manifest is `routes.json`; editing
`config.template.yaml` alone does not change live routes. The local APISIX
instance has User, Collaboration, and Group HTTP upstreams. The Group route is
`/group-service/*` and rewrites the prefix before proxying to
`group-service:8005`.

| Upstream | Address | Health path |
| --- | --- | --- |
| User Service | `user-service:8000` | `/health` |
| Collaboration Service | `collaboration-service:8000` | `/health` |
| Group Service | `group-service:8005` | `/` |

The local Group Service stack uses `docker-compose.group-dev.yml` in the
backend checkout. It joins `circleup-internal` and `apisix_circleup-apisix`
for APISIX HTTP traffic. Its REST listener is bound to localhost on port 8005.
Group-to-User gRPC uses mTLS on port 50051 against `user-service:50051`, the
compose-managed User Service from `apisix/docker-compose.yml`; APISIX does
not route that port. There is a single User Service: it serves both HTTP (via
APISIX) and the mTLS gRPC endpoints.

The frontend uses `/group-service` and the Vite proxy forwards it to
`http://127.0.0.1:8005`. Group API calls send the logged-in bearer token.
APISIX preserves the Authorization header and does not validate JWTs itself;
backend services validate their own requests.

## Local security configuration

The Group client and server certificates are local development credentials
stored under `C:\ProgramData\CircleUp\pki`. The Group client certificate uses
the `spiffe://circleup/group-service` URI SAN, and User Service authorizes that
identity over mTLS. The local trust bundle retains the existing root CA and
adds the Group development CA. Do not commit private keys or the local
`.env.group-dev` file.

The APISIX listener is HTTP-only on port 9080 for local development. A
production-facing TLS listener and gateway certificate are not configured
here.

## Applying route changes

Preview the route manifest without contacting APISIX:

```powershell
python .\apisix\provision_routes.py
```

The provisioner defaults to dry-run. With an authorized local Admin API key in
`APISIX_ADMIN_KEY`, `--apply` sends upstream and route `PUT` requests. It does
not delete resources or print the key. Route updates change live gateway
behavior.

## Validation

The frontend production build and lint pass. Local HTTP checks confirm the
Group route, bearer-token forwarding, and backend 401 behavior. A Group
Service mTLS lookup reaches User Service and returns the expected not-found
response for a synthetic email. The persistent local Group database is at
Alembic revision `e95357d4286a`.
