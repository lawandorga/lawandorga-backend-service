from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from core.seedwork.storage import download_and_decrypt_file


@pytest.mark.parametrize(
    "operation, code, expected",
    [
        ("HeadObject", "404", FileNotFoundError),
        ("GetObject", "NoSuchKey", FileNotFoundError),
        ("HeadObject", "403", ClientError),
        ("GetObject", "NoSuchBucket", ClientError),
    ],
)
def test_s3_error_on_first_read(operation, code, expected):
    with patch("core.seedwork.storage.default_storage.open") as open_file:
        open_file.return_value.read.side_effect = ClientError(
            {"Error": {"Code": code}}, operation
        )
        with pytest.raises(expected):
            download_and_decrypt_file("document.enc", "key")
