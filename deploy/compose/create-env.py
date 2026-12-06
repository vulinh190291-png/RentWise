"""Generate a private Compose env file in this directory, without overwriting it."""
import base64
import os
from pathlib import Path
import secrets

path = Path(__file__).with_name(".env")
keys = ("RW_MYSQL_ROOT", "RW_TRAINING_PASSWORD", "RW_PROFILE_PASSWORD", "RW_CONTENT_PASSWORD",
        "RW_JWT_SECRET", "RW_INTERNAL_KEY", "RW_NACOS_PASSWORD", "RW_NACOS_IDENTITY")
values = {key: secrets.token_hex(32) for key in keys}
values["RW_NACOS_TOKEN"] = base64.b64encode(secrets.token_bytes(48)).decode("ascii")
with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="ascii") as file:
    for key, value in values.items():
        file.write(f"{key}={value}\n")
print("Created deploy/compose/.env. Keep it private and retain it with the data volume.")
