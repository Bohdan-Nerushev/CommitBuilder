import keyring
from keyring.errors import NoKeyringError, PasswordDeleteError

from commit_builder.domain.ports.secret_port import SecretPort

_SERVICE_PREFIX = "commit-builder"


class KeyringAdapter:
    def store(self, service: str, key: str, value: str) -> None:
        try:
            keyring.set_password(f"{_SERVICE_PREFIX}/{service}", key, value)
        except NoKeyringError as exc:
            raise RuntimeError("No system keyring available") from exc

    def retrieve(self, service: str, key: str) -> str | None:
        try:
            return keyring.get_password(f"{_SERVICE_PREFIX}/{service}", key)
        except NoKeyringError as exc:
            raise RuntimeError("No system keyring available") from exc

    def delete(self, service: str, key: str) -> None:
        try:
            keyring.delete_password(f"{_SERVICE_PREFIX}/{service}", key)
        except PasswordDeleteError:
            pass
        except NoKeyringError as exc:
            raise RuntimeError("No system keyring available") from exc


# Ensure protocol compliance
_secret_port_compliance: SecretPort = KeyringAdapter()
