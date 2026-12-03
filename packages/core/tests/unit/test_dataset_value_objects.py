import hashlib

import pytest

from core.modules.dataset.domain.value_objects import Checksum, StoragePath
from core.shared.domain.errors import ValidationError


def test_checksum_is_sha256_hex() -> None:
    assert Checksum.of(b"abc").value == hashlib.sha256(b"abc").hexdigest()


def test_checksum_rejects_non_hex() -> None:
    with pytest.raises(ValidationError):
        Checksum("nope")


@pytest.mark.parametrize("bad", ["", "/abs/path", "raw/../secrets"])
def test_storage_path_rejects_unsafe_values(bad: str) -> None:
    with pytest.raises(ValidationError):
        StoragePath(bad)
