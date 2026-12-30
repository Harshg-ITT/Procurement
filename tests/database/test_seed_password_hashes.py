import hashlib
import re
from pathlib import Path


def test_seeded_demo_passwords_have_unique_valid_scrypt_hashes() -> None:
    migrations = Path(__file__).parents[2] / "database" / "migrations"
    seed_script = (migrations / "003_seed_demo_data.sql").read_text(
        encoding="utf-8"
    )
    update_script = (migrations / "005_widen_password_hash.sql").read_text(
        encoding="utf-8"
    )
    hashes = re.findall(r"0x([0-9a-f]{98})", seed_script)
    updated_hashes = re.findall(r"0x([0-9a-f]{98})", update_script)

    assert len(hashes) == 6
    assert len(set(hashes)) == 6
    assert set(updated_hashes) == set(hashes)
    for encoded_hash in hashes:
        raw_hash = bytes.fromhex(encoded_hash)
        assert raw_hash[0] == 1
        salt, expected_digest = raw_hash[1:17], raw_hash[17:]
        actual_digest = hashlib.scrypt(
            b"Demo@123",
            salt=salt,
            n=2**14,
            r=8,
            p=1,
            dklen=32,
        )
        assert actual_digest == expected_digest
