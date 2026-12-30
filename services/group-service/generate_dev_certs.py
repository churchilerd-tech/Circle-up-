from datetime import datetime, timedelta, timezone
from pathlib import Path
from ipaddress import ip_address

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

cert_dir = Path("certs")
now = datetime.now(timezone.utc)


def create_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def save_key(key, filename):
    (cert_dir / filename).write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )


def save_cert(cert, filename):
    (cert_dir / filename).write_bytes(
        cert.public_bytes(serialization.Encoding.PEM)
    )


ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
ca_name = x509.Name([
    x509.NameAttribute(NameOID.COMMON_NAME, "CircleUp Local Development Root CA")
])

ca_cert = (
    x509.CertificateBuilder()
    .subject_name(ca_name)
    .issuer_name(ca_name)
    .public_key(ca_key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(minutes=5))
    .not_valid_after(now + timedelta(days=3650))
    .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
    .add_extension(
        x509.KeyUsage(
            digital_signature=True,
            key_cert_sign=True,
            crl_sign=True,
            key_encipherment=False,
            data_encipherment=False,
            key_agreement=False,
            content_commitment=False,
            encipher_only=False,
            decipher_only=False,
        ),
        critical=True,
    )
    .sign(ca_key, hashes.SHA256())
)

save_key(ca_key, "root_ca_key.pem")
save_cert(ca_cert, "root_ca_cert.pem")


def issue_certificate(common_name, filename, key_filename, server=False):
    key = create_key()
    subject = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, common_name)
    ])

    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([
                ExtendedKeyUsageOID.SERVER_AUTH if server
                else ExtendedKeyUsageOID.CLIENT_AUTH
            ]),
            critical=False,
        )
    )

    if server:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName("localhost"),
                x509.DNSName("group-service"),
                x509.IPAddress(ip_address("127.0.0.1")),
            ]),
            critical=False,
        )

    cert = builder.sign(ca_key, hashes.SHA256())
    save_key(key, key_filename)
    save_cert(cert, filename)


issue_certificate(
    "group-service",
    "group_server_cert.pem",
    "group_server_key.pem",
    server=True,
)

issue_certificate(
    "group-service-test-client",
    "test_client_cert.pem",
    "test_client_key.pem",
)

print("Development CA and mTLS certificates generated successfully.")
