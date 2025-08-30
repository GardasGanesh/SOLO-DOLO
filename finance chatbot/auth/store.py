from __future__ import annotations

import json
import os
import secrets
import time
from dataclasses import dataclass
from hashlib import pbkdf2_hmac
from typing import Optional, Dict


USERS_DB_PATH = os.path.join(os.path.dirname(__file__), "users.json")


def _ensure_db_file() -> None:
    folder = os.path.dirname(USERS_DB_PATH)
    os.makedirs(folder, exist_ok=True)
    if not os.path.exists(USERS_DB_PATH):
        with open(USERS_DB_PATH, "w", encoding="utf-8") as f:
            json.dump({"users": {}}, f)


def _load_db() -> Dict:
    _ensure_db_file()
    with open(USERS_DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_db(data: Dict) -> None:
    with open(USERS_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _hash_password(password: str, salt: Optional[str] = None) -> Dict[str, str]:
    salt = salt or secrets.token_hex(16)
    dk = pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000)
    return {"salt": salt, "hash": dk.hex()}


def _verify_password(password: str, salt: str, expected_hash: str) -> bool:
    computed = _hash_password(password, salt)
    return secrets.compare_digest(computed["hash"], expected_hash)


def create_user(email: str, password: str, full_name: str | None = None) -> bool:
    email = (email or "").strip().lower()
    if not email or not password:
        return False
    db = _load_db()
    if email in db.get("users", {}):
        return False
    ph = _hash_password(password)
    db["users"][email] = {
        "email": email,
        "full_name": full_name or "",
        "password": ph["hash"],
        "salt": ph["salt"],
        "created_at": int(time.time()),
    }
    _save_db(db)
    return True


def authenticate(email: str, password: str) -> bool:
    email = (email or "").strip().lower()
    db = _load_db()
    user = db.get("users", {}).get(email)
    if not user:
        return False
    return _verify_password(password, user["salt"], user["password"])


def get_user(email: str) -> Optional[Dict]:
    email = (email or "").strip().lower()
    db = _load_db()
    return db.get("users", {}).get(email)

