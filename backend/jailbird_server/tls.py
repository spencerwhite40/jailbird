"""Self-signed home CA + server certificate for the HTTPS listener (iOS 10+ devices, desktop, MCP).
Devices that should validate it install the CA once (that's a Phase 3 Hub-enrollment step);
the MCP server and desktop pin the CA file directly."""
from __future__ import annotations

import ipaddress
import socket
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from .config import Settings


def _write_key(path, key):
    path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                       serialization.NoEncryption()))
    try:
        path.chmod(0o600)
    except OSError:
        pass


_IPS: list[str] | None = None


def _resolve_hostname(out: set, timeout: float = 3.0) -> None:
    """Addresses the hostname resolves to, given up after `timeout`: on some Macs the lookup goes to mDNS and
    takes ~30 s, which would stall every certificate check."""
    import threading
    found: list[str] = []

    def work():
        try:
            for info in socket.getaddrinfo(socket.gethostname(), None):
                found.append(info[4][0].split("%")[0])
        except (OSError, UnicodeError):   # hostname that isn't valid DNS (e.g. a label over 63 chars)
            pass
    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(timeout)
    out.update(found)


def local_ips() -> list[str]:
    global _IPS
    if _IPS is not None:
        return list(_IPS)
    ips = {"127.0.0.1"}
    _resolve_hostname(ips)
    try:  # the address this machine uses to reach the LAN
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    _IPS = sorted(ips)
    return list(_IPS)


def ensure_certs(settings: Settings, regenerate_server: bool = False) -> tuple[str, str, str]:
    d = settings.tls_dir
    d.mkdir(parents=True, exist_ok=True)
    ca_crt, ca_key, srv_crt, srv_key = d / "ca.crt", d / "ca.key", d / "server.crt", d / "server.key"
    now = datetime.now(timezone.utc)

    if not ca_crt.exists():
        k = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "ARK Project Home CA")])
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
                .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(days=1))
                .not_valid_after(now + timedelta(days=3650))
                .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(k.public_key()), critical=False)
                .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=True, crl_sign=True,
                                             content_commitment=False, key_encipherment=False,
                                             data_encipherment=False, key_agreement=False,
                                             encipher_only=False, decipher_only=False), critical=True)
                .sign(k, hashes.SHA256()))
        _write_key(ca_key, k)
        ca_crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        regenerate_server = True

    if regenerate_server or not srv_crt.exists():
        ca_k = serialization.load_pem_private_key(ca_key.read_bytes(), None)
        ca_c = x509.load_pem_x509_certificate(ca_crt.read_bytes())
        k = ec.generate_private_key(ec.SECP256R1())
        host = socket.gethostname()
        sans: list[x509.GeneralName] = [x509.DNSName("localhost")]
        valid = lambda h: all(0 < len(lbl) <= 63 and lbl.isascii() for lbl in h.split("."))  # noqa: E731
        if host and host != "localhost" and valid(host):
            sans += [x509.DNSName(host)] + ([x509.DNSName(f"{host}.local")] if not host.endswith(".local") else [])
        for ip in local_ips():
            try:
                sans.append(x509.IPAddress(ipaddress.ip_address(ip)))
            except ValueError:
                pass
        # 825 days: the longest lifetime Apple platforms accept for a TLS server certificate.
        cert = (x509.CertificateBuilder()
                # CommonName is capped at 64 chars (X.509); long hostnames (seen on macOS) live in the SANs only.
                .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,
                                                            host if 0 < len(host) <= 64 else "ARK Project server")]))
                .issuer_name(ca_c.subject).public_key(k.public_key())
                .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(days=1))
                .not_valid_after(now + timedelta(days=825))
                .add_extension(x509.SubjectAlternativeName(sans), critical=False)
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                .add_extension(x509.KeyUsage(digital_signature=True, key_cert_sign=False, crl_sign=False,
                                             content_commitment=False, key_encipherment=False,
                                             data_encipherment=False, key_agreement=True,
                                             encipher_only=False, decipher_only=False), critical=True)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(k.public_key()), critical=False)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_c.public_key()), critical=False)
                .sign(ca_k, hashes.SHA256()))
        _write_key(srv_key, k)
        srv_crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return str(ca_crt), str(srv_crt), str(srv_key)
