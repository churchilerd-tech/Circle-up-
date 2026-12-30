from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

cert_dir = Path("certs")

ca_key = serialization.load_pem_private_key(
    (cert_dir / "ca.key").read_bytes(),
    password=None,
)

ca_cert = x509.load_pem_x509_certificate(
    (cert_dir / "ca.crt").read_bytes()
)

server_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=3072,
)

subject = x509.Name([
    x509.NameAttribute(NameOID.COUNTRY_NAME, "IN"),
    x509.NameAttribute(NameOID.ORGANIZATION_NAME, "CircleUp"),
    x509.NameAttribute(NameOID.COMMON_NAME, "collaboration-service"),
])

now = datetime.now(timezone.utc)

server_cert = (
    x509.CertificateBuilder()
    .subject_name(subject)
    .issuer_name(ca_cert.subject)
    .public_key(server_key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(minutes=5))
    .not_valid_after(now + timedelta(days=365))
    .add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName("localhost"),
            x509.IPAddress(__import__("ipaddress").ip_address("127.0.0.1")),
        ]),
        critical=False,
    )
    .add_extension(
        x509.BasicConstraints(ca=False, path_length=None),
        critical=True,
    )
    .add_extension(
        x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),
        critical=False,
    )
    .sign(ca_key, hashes.SHA256())
)

(cert_dir / "collaboration-server.key").write_bytes(
    server_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
)

(cert_dir / "collaboration-server.crt").write_bytes(
    server_cert.public_bytes(serialization.Encoding.PEM)
)

print("Collaboration server certificate generated successfully.")
