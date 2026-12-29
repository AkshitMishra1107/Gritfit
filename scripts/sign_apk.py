"""Sign a built release APK locally. Publisher keys never leave this computer."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import secrets
import shutil
import subprocess

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID


ROOT = Path(__file__).resolve().parents[1]


def publisher_key(directory, require_existing=False):
    directory.mkdir(parents=True, exist_ok=True)
    keystore, password_file = directory / "gritfit-release.p12", directory / "password.txt"
    if require_existing and not (keystore.is_file() and password_file.is_file()):
        raise RuntimeError("The existing publisher identity is unavailable in this environment. Refusing to create a replacement.")
    if keystore.exists() or password_file.exists():
        if not keystore.is_file() or not password_file.is_file():
            raise RuntimeError("The existing publisher key or password is missing. Restore both; do not create a different identity.")
        pkcs12.load_key_and_certificates(keystore.read_bytes(), password_file.read_bytes().strip())
        return keystore, password_file
    password = secrets.token_urlsafe(36).encode()
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Gritfit Android Publisher")])
    now = datetime.now(timezone.utc)
    certificate = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                   .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(days=1))
                   .not_valid_after(now+timedelta(days=365*30)).sign(key, hashes.SHA256()))
    content = pkcs12.serialize_key_and_certificates(b"gritfit", key, certificate, None, serialization.BestAvailableEncryption(password))
    # Exclusive creation prevents silently replacing a previously generated identity.
    with open(password_file, "xb") as stream:
        stream.write(password + b"\n")
    with open(keystore, "xb") as stream:
        stream.write(content)
    for path in (password_file, keystore):
        os.chmod(path, 0o600)
    return keystore, password_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--signer", required=True, type=Path, help="Official Android SDK apksigner.jar")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "gritfit.apk")
    parser.add_argument("--require-existing-key", action="store_true")
    parser.add_argument("--expected-certificate-sha256", help="Refuse a publisher identity that cannot update the earlier APK")
    args = parser.parse_args()
    java = shutil.which("java")
    if not java or not args.apk.is_file() or not args.signer.is_file():
        parser.error("Java, the unsigned release APK and the official apksigner.jar are required.")
    # Keep publisher credentials outside the source checkout, which may be synced.
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    location = base / "Gritfit" / "signing"
    previous = ROOT / "data" / "signing"
    if previous.exists() and not location.exists():
        raise RuntimeError(f"Move the existing signing directory privately to {location} before signing.")
    keystore, password = publisher_key(location, args.require_existing_key)
    if args.expected_certificate_sha256:
        _, certificate, _ = pkcs12.load_key_and_certificates(keystore.read_bytes(), password.read_bytes().strip())
        if certificate is None or certificate.fingerprint(hashes.SHA256()).hex() != args.expected_certificate_sha256.lower():
            raise RuntimeError("Publisher certificate differs from the expected update identity. Refusing to sign.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([java, "-jar", str(args.signer), "sign", "--ks", str(keystore), "--ks-type", "PKCS12",
                    "--ks-key-alias", "gritfit", "--ks-pass", "file:" + str(password),
                    "--out", str(args.output), str(args.apk)], check=True)
    subprocess.run([java, "-jar", str(args.signer), "verify", "--verbose", "--print-certs", str(args.output)], check=True)
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    args.output.with_suffix(".apk.sha256").write_text(digest + "  " + args.output.name + "\n", encoding="ascii")
    print("Verified signed APK:", args.output)
    print("Back up this directory privately to keep publishing compatible updates:", location)


if __name__ == "__main__":
    main()
