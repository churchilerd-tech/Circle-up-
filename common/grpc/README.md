# CircleUp shared gRPC

The `common.grpc` package provides synchronous gRPC mTLS helpers for services in
this repository:

- `create_secure_server` loads a service certificate/key, trusts the supplied
  Root CA, and requires a client certificate.
- `create_secure_channel` loads a client certificate/key and validates the
  server chain and server name using the supplied Root CA and channel target.
- `RequestInterceptor` is the application-level request hook. TLS establishes
  the peer identity; authorization policy belongs in this hook, not in JWT
  verification.

The generated User Service API is in `proto/user/user.proto`. Its
`CheckTokenRevocation` response's `valid` field preserves the existing User
Service semantics: the user must exist, `token_version` must match, and the
`jti` must not exist in PostgreSQL's `revoked_tokens` table. The User Service
REST endpoint remains available. Collaboration sends `jti`, `sub`, and
`token_version` and rejects `valid=false`.

## Imports and dependencies

From the repository root, install the common gRPC dependencies:

```powershell
& .\.venv\Scripts\python.exe -m pip install -r common\grpc\requirements.txt
```

Services use the shared dependency file from their own requirements file. The
repository root must be on `PYTHONPATH` when a service imports `common.grpc`
and `proto.user`.

The shared helpers can be used directly by other services as follows:

```python
from common.grpc.client import create_secure_channel
from proto.user import user_pb2_grpc

channel = create_secure_channel(
    target,
    client_cert_path,
    client_key_path,
    root_ca_path,
)
try:
    user_stub = user_pb2_grpc.UserServiceStub(channel)
    # Invoke a generated RPC with a deadline.
finally:
    channel.close()
```

For servers, call `create_secure_server(...)`, register the generated
servicer(s), and start/stop the returned server as part of the service
lifecycle. The User Service's `create_user_grpc_server(...)` does this
registration and adds its client-identity authorization interceptor.

## Generate Python gRPC files

From the repository root:

```powershell
& .\.venv\Scripts\python.exe -m grpc_tools.protoc `
  -I . `
  --python_out=. `
  --grpc_python_out=. `
  proto\user\user.proto
```

This generates `proto\user\user_pb2.py` and
`proto\user\user_pb2_grpc.py`.

## Run a service

The User Service starts gRPC within its FastAPI lifespan only when
`GRPC_ENABLED=true`. REST-only startup remains available when it is unset or
false. When enabled, set:

```text
GRPC_BIND_ADDRESS=0.0.0.0:50051
GRPC_SERVER_CERT_PATH=/run/secrets/user-server-cert
GRPC_SERVER_KEY_PATH=/run/secrets/user-server-key
GRPC_ROOT_CA_PATH=/run/secrets/root-ca-cert
```

The server registers the generated User Service and requires the client URI
SAN `spiffe://circleup/collaboration-service`. Unauthenticated peers and
different client identities are rejected by the request interceptor.

Collaboration uses:

```text
USER_SERVICE_GRPC_TARGET=user-service:50051
GRPC_CLIENT_CERT_PATH=/run/secrets/collaboration-client-cert
GRPC_CLIENT_KEY_PATH=/run/secrets/collaboration-client-key
GRPC_ROOT_CA_PATH=/run/secrets/root-ca-cert
```

The target hostname must be present in the User Service server certificate's
DNS SAN. The approved local target is valid only on the shared Compose network.

## Certificate custody and issuance

Production certificate files are expected under
`C:\ProgramData\CircleUp\pki\`; JWT keys are mounted from
`C:\ProgramData\CircleUp\jwt\`. Test-only certificates use
`C:\ProgramData\CircleUp\pki-tests\`.

The Root CA private key belongs in a separate restricted/offline CA location.
It must never be mounted into a service container or added to Git. Distribute
only the reviewed Root CA public certificate as the trust anchor. Generate a
service private key on that service's host or approved secret store, create a
CSR, and have the CA administrator issue it under the certificate policy.
Protect service keys with Windows ACLs and mount them read-only at runtime.
Do not use the JWT signing key as an mTLS key.
Git and Docker ignore certificate, CSR, and private-key/keystore file
extensions by default. If policy approves distributing the public Root CA
certificate, add a narrow reviewed exception for that public file only; never
add an exception for private material.

The approved local leaf-certificate identities and usages are:

| Service role | SAN | EKU |
| --- | --- | --- |
| User Service server | `DNS:user-service` | `serverAuth` |
| Collaboration client | `URI:spiffe://circleup/collaboration-service` | `clientAuth` |

Use separate client and server keys/certificates. The current Collaboration
deployment is a gRPC client only. If it later accepts gRPC connections, issue a
separate server certificate and configure its server listener.

For the full six-service rollout, apply the same issuance process independently
to User, Group, Collaboration, Shared, Notification, and Call Services: every
gRPC listener needs its own server certificate with its approved deployment
DNS name and `serverAuth`; every gRPC caller needs a distinct client
certificate with an approved service URI identity and `clientAuth`. Never
reuse keys across services. Only the User Service server and Collaboration
client identities are established in the current integration. The other four
services' deployment DNS names, gRPC roles, and authorized client identities
must be confirmed from their deployment topology and service policies before
their CSRs are created; this avoids inventing SANs or authorizing unknown peers.

An example PowerShell CSR workflow (run on the respective service host; keep
the working directory outside the repository) is:

```powershell
$work = 'C:\ProgramData\CircleUp\pki\services\user-service'
New-Item -ItemType Directory -Force -Path $work | Out-Null
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
icacls $work /inheritance:r /grant:r `
  "${identity}:(OI)(CI)F" `
  "SYSTEM:(OI)(CI)F" `
  "BUILTIN\Administrators:(OI)(CI)F"
$key = Join-Path $work 'server.key'
$csr = Join-Path $work 'server.csr'
$config = Join-Path $work 'server-req.cnf'

@'
[req]
prompt = no
distinguished_name = dn
req_extensions = extensions
[dn]
CN = user-service
[extensions]
subjectAltName = DNS:user-service
extendedKeyUsage = serverAuth
'@ | Set-Content -Encoding ascii $config

openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out $key
openssl req -new -key $key -out $csr -config $config
```

The ACL above is an example; restrict access to the authorized host
administrators and runtime secret-management identity for your deployment.
Send only the CSR to the CA administrator. The CA must issue the certificate
with the requested SAN and EKU. For the distinct Collaboration client key, use
a separate work directory and a CSR configuration with:

```ini
[dn]
CN = collaboration-service
[extensions]
subjectAltName = URI:spiffe://circleup/collaboration-service
extendedKeyUsage = clientAuth
```

The CA private key never leaves its CA location. Verify issued certificates
with the Root CA certificate and inspect their SAN and EKU before mounting:

```powershell
openssl verify -CAfile $rootCaPath $issuedCertPath
openssl x509 -in $issuedCertPath -noout -ext subjectAltName -ext extendedKeyUsage
```

No production Root CA or service certificate is generated by this workflow
until the CA's public certificate and issued leaf certificates are present in
the approved external locations.

## Local Docker Compose

The new root `docker-compose.yml` defines only User Service and Collaboration
Service on `circleup-internal`; it does not start or overwrite APISIX. The
Compose service name `user-service` provides the approved DNS target on that
network. The User Service Docker image uses the repository root as its build
context and does not copy key files into the image.

Compose reads the User Service environment from the ignored
`user-service\.env`. Set `DATABASE_URL` in the host environment for the
Collaboration Service; do not put credentials in the Compose file. Compose
secret source paths can be overridden with the `CIRCLEUP_*_FILE` environment
variables defined in `docker-compose.yml`. With local file-backed Compose
secrets the files remain on the host; host ACLs are the protection boundary.

After the external files and database configuration are available:

```powershell
$env:DATABASE_URL = '<value from your approved secret source>'
docker compose config --quiet
docker compose up --build
```

Compose mounts the JWT keys at `/app/user-service/keys/private.pem` and
`/app/user-service/keys/public.pem`, and sets `JWT_PRIVATE_KEY_PATH` and
`JWT_PUBLIC_KEY_PATH` to those paths. On Windows outside Compose,
`JWT_PRIVATE_KEY_PATH` defaults to
`C:\ProgramData\CircleUp\jwt\private.pem`; `JWT_PUBLIC_KEY_PATH` defaults to
the existing public key under `user-service\keys\public.pem`. Set the
environment variables explicitly when using another approved secret store.
The Root CA private key is not a Compose secret and must never be mounted.

## Validation

Run User Service tests with the test PKI path configured to include live mTLS
tests. The integration test creates a short-lived isolated test CA and
certificates under the external directory and removes its own temporary
subdirectory after the run:

```powershell
$root = 'D:\project fsd\circleup\Circle-up-'
$env:PYTHONPATH = $root
$env:CIRCLEUP_TEST_PKI_ROOT = 'C:\ProgramData\CircleUp\pki-tests'
Set-Location "$root\user-service"
& .\venv\Scripts\python.exe -m unittest discover -s tests -v
```

This suite covers the trusted Collaboration certificate, a missing client
certificate, an untrusted client certificate, an untrusted server Root CA, and
a DNS SAN mismatch. It also exercises `GetUser` and token validity over mTLS.

Run Collaboration client tests:

```powershell
$root = 'D:\project fsd\circleup\Circle-up-'
$env:PYTHONPATH = $root
Set-Location "$root\services\collaboration-service"
& "$root\user-service\venv\Scripts\python.exe" -m unittest discover -s tests -v
```

Build the User Service image from the repository root (the build context must be the
repo root so the shared `common/` and `proto/` modules are included):

```powershell
Set-Location 'D:\project fsd\circleup\Circle-up-'
docker build --tag circleup-user-service:local --file user-service\Dockerfile .
```

The compose-managed User Service is built and run by the APISIX stack as the
`user-service` service (container `apisix-user-service-1`, network alias
`user-service`):

```powershell
Set-Location 'D:\project fsd\circleup\Circle-up-\apisix'
docker compose -p apisix -f docker-compose.yml up -d --build user-service
```
