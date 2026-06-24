from pathlib import Path

from cryptography.fernet import Fernet

from commit_builder.config.defaults import CONFIG_DIR
from commit_builder.domain.ports.secret_port import SecretPort


class FernetSecretAdapter:
    def __init__(self, key_path: Path | None = None) -> None:
        self._key_path = key_path or (CONFIG_DIR / ".master.key")
        self._fernet = self._get_or_create_fernet()

    def _get_or_create_fernet(self) -> Fernet:
        if not self._key_path.exists():
            self._key_path.parent.mkdir(parents=True, exist_ok=True)
            key = Fernet.generate_key()
            self._key_path.write_bytes(key)
            self._key_path.chmod(0o600)
        else:
            key = self._key_path.read_bytes()
        return Fernet(key)

    def _get_file_path(self, service: str, key: str) -> Path:
        secrets_dir = self._key_path.parent / "secrets" / service
        secrets_dir.mkdir(parents=True, exist_ok=True)
        return secrets_dir / key

    def store(self, service: str, key: str, value: str) -> None:
        file_path = self._get_file_path(service, key)
        encrypted_value = self._fernet.encrypt(value.encode())
        file_path.write_bytes(encrypted_value)
        file_path.chmod(0o600)

    def retrieve(self, service: str, key: str) -> str | None:
        file_path = self._get_file_path(service, key)
        if not file_path.exists():
            return None
        try:
            encrypted_value = file_path.read_bytes()
            decrypted_value = self._fernet.decrypt(encrypted_value)
            return decrypted_value.decode()
        except Exception:
            return None

    def delete(self, service: str, key: str) -> None:
        file_path = self._get_file_path(service, key)
        if file_path.exists():
            file_path.unlink()


# Ensure protocol compliance
_secret_port_compliance: SecretPort = FernetSecretAdapter()
