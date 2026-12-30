from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

cert_dir = Path("certs")
cert_dir.mkdir(exist_ok=True)

# Generate CA private key
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=3072
)

# Create CA identity
subject = issuer = x509.Name([
    x509.NameAttribute(NameOID.COUNTRY_NAME, "IN"),
    x509.NameAttribute(NameOID.ORGANIZATION_NAME, "CircleUp"),
    x509.NameAttribute(NameOID.COMMON_NAME, "CircleUp Root CA"),
])

now = datetime.now(timezone.utc)

# Create CA certificate
certificate = (
    x509.CertificateBuilder()
    .subject_name(subject)
    .issuer_name(issuer)
    .public_key(private_key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - timedelta(minutes=5))
    .not_valid_after(now + timedelta(days=3650))
    .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
    .add_extension(
        x509.KeyUsage(
            digital_signature=True,
            content_commitment=False,
            key_encipherment=False,
            data_encipherment=False,
            key_agreement=False,
            key_cert_sign=True,
            crl_sign=True,
            encipher_only=None,
            decipher_only=None,
        ),
        critical=True,
    )
    .sign(private_key, hashes.SHA256())
)

# Save CA private key
(cert_dir / "ca.key").write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
)

# Save CA certificate
(cert_dir / "ca.crt").write_bytes(
    certificate.public_bytes(serialization.Encoding.PEM)
)

print("CircleUp Root CA generated successfully.")
print("Files created: certs/ca.key and certs/ca.crt")
