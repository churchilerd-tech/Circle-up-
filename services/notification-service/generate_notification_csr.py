from pathlib import Path
from ipaddress import ip_address

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

cert_dir = Path("services/notification-service/certs")
cert_dir.mkdir(parents=True, exist_ok=True)

# Generate a new RSA private key.
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=2048
)

# Define the certificate identity.
subject = x509.Name([
    x509.NameAttribute(
        NameOID.COMMON_NAME,
        "notification-service"
    )
])

# Include service and local development names.
san = x509.SubjectAlternativeName([
    x509.DNSName("notification-service"),
    x509.DNSName("localhost"),
    x509.IPAddress(ip_address("127.0.0.1")),
])

csr = (
    x509.CertificateSigningRequestBuilder()
    .subject_name(subject)
    .add_extension(san, critical=False)
    .sign(private_key, hashes.SHA256())
)

# Save the private key locally.
(cert_dir / "notification-server.key").write_bytes(
    private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption()
    )
)

# Save the CSR for the CA owner.
(cert_dir / "notification-server.csr").write_bytes(
    csr.public_bytes(serialization.Encoding.PEM)
)

print("Private key generated successfully.")
print("CSR generated successfully.")
print("Location:", cert_dir)
