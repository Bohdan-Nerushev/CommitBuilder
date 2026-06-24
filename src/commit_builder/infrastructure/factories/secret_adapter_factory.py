import keyring

from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.infrastructure.adapters.fernet_secret_adapter import (
    FernetSecretAdapter,
)
from commit_builder.infrastructure.adapters.keyring_adapter import KeyringAdapter


class SecretAdapterFactory:
    @staticmethod
    def get_adapter() -> SecretPort:
        backend = keyring.get_keyring()
        if "fail" in backend.__class__.__name__.lower():
            return FernetSecretAdapter()
        try:
            keyring.set_password("commit-builder-check", "test", "test")
            keyring.delete_password("commit-builder-check", "test")
            return KeyringAdapter()
        except Exception:
            return FernetSecretAdapter()
