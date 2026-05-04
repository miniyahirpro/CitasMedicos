import json
from typing import Any

from cryptography.fernet import Fernet

from app.core.config import get_settings


class ClinicalDataEncryptor:
    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode("utf-8"))

    def encrypt(self, payload: dict[str, Any]) -> str:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        return self._fernet.encrypt(raw).decode("utf-8")

    def decrypt(self, token: str) -> dict[str, Any]:
        raw = self._fernet.decrypt(token.encode("utf-8")).decode("utf-8")
        return json.loads(raw)


encryptor = ClinicalDataEncryptor(get_settings().clinical_encryption_key)
