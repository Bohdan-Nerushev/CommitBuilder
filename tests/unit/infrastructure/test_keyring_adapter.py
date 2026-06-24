import keyring
import pytest
from keyring.errors import NoKeyringError

from commit_builder.infrastructure.adapters.fernet_secret_adapter import (
    FernetSecretAdapter,
)
from commit_builder.infrastructure.adapters.keyring_adapter import KeyringAdapter
from commit_builder.infrastructure.factories.secret_adapter_factory import (
    SecretAdapterFactory,
)


def test_keyring_adapter_workflow(mocker) -> None:
    mocker.patch("keyring.set_password")
    mocker.patch("keyring.get_password", return_value="my-secret")
    mocker.patch("keyring.delete_password")

    adapter = KeyringAdapter()
    adapter.store("service", "key", "value")
    keyring.set_password.assert_called_once_with(
        "commit-builder/service", "key", "value"
    )

    val = adapter.retrieve("service", "key")
    assert val == "my-secret"
    keyring.get_password.assert_called_once_with(
        "commit-builder/service", "key"
    )

    adapter.delete("service", "key")
    keyring.delete_password.assert_called_once_with(
        "commit-builder/service", "key"
    )


def test_keyring_adapter_no_keyring(mocker) -> None:
    mocker.patch("keyring.set_password", side_effect=NoKeyringError("No keyring"))
    adapter = KeyringAdapter()
    with pytest.raises(RuntimeError, match="No system keyring available"):
        adapter.store("service", "key", "value")


def test_fernet_secret_adapter_workflow(tmp_path) -> None:
    key_path = tmp_path / ".master.key"
    adapter = FernetSecretAdapter(key_path=key_path)

    assert key_path.exists()

    adapter.store("my-service", "my-key", "my-secret-val")

    val = adapter.retrieve("my-service", "my-key")
    assert val == "my-secret-val"

    assert adapter.retrieve("my-service", "non-existent") is None

    adapter.delete("my-service", "my-key")
    assert adapter.retrieve("my-service", "my-key") is None


def test_secret_adapter_factory_keyring_working(mocker) -> None:
    mocker.patch("keyring.get_keyring")
    mocker.patch("keyring.set_password")
    mocker.patch("keyring.delete_password")

    adapter = SecretAdapterFactory.get_adapter()
    assert isinstance(adapter, KeyringAdapter)


def test_secret_adapter_factory_keyring_fail_backend(mocker) -> None:
    class FailKeyring:
        pass

    mocker.patch("keyring.get_keyring", return_value=FailKeyring())

    adapter = SecretAdapterFactory.get_adapter()
    assert isinstance(adapter, FernetSecretAdapter)


def test_secret_adapter_factory_keyring_error(mocker) -> None:
    mocker.patch("keyring.get_keyring")
    mocker.patch("keyring.set_password", side_effect=Exception("DBus Error"))

    adapter = SecretAdapterFactory.get_adapter()
    assert isinstance(adapter, FernetSecretAdapter)
