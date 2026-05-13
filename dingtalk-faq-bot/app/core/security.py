import base64
import json
import time
import hashlib
import hmac
import struct
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

from app.core.config import get_settings


def verify_signature(timestamp: str, nonce: str, encrypt: str, token: str) -> str:
    """DingTalk signature verification. Returns the computed signature."""
    raw = "".join(sorted([token, timestamp, nonce]))
    return hashlib.sha1(raw.encode()).hexdigest()


class DingTalkCrypto:
    """Handle DingTalk message encryption/decryption."""

    def __init__(self):
        settings = get_settings()
        self.token = settings.dingtalk_token
        self.encoding_aes_key = settings.dingtalk_encoding_aes_key
        self.corp_id = settings.dingtalk_corp_id
        self.aes_key = base64.b64decode(self.encoding_aes_key + "=")

    def decrypt(self, encrypted_msg: str) -> str:
        """Decrypt a DingTalk encrypted message."""
        cipher = AES.new(self.aes_key, AES.MODE_CBC, iv=self.aes_key[:16])
        raw = base64.b64decode(encrypted_msg)
        decrypted = unpad(cipher.decrypt(raw), AES.block_size)
        content_len = struct.unpack("!I", decrypted[16:20])[0]
        content = decrypted[20:20 + content_len].decode("utf-8")
        return content

    def encrypt(self, msg: str) -> str:
        """Encrypt a response message for DingTalk."""
        import secrets
        random_bytes = secrets.token_bytes(16)
        msg_bytes = msg.encode("utf-8")
        length_bytes = struct.pack("!I", len(msg_bytes))
        corp_bytes = self.corp_id.encode("utf-8")
        plaintext = random_bytes + length_bytes + msg_bytes + corp_bytes
        cipher = AES.new(self.aes_key, AES.MODE_CBC, iv=self.aes_key[:16])
        pad_len = AES.block_size - (len(plaintext) % AES.block_size)
        plaintext += bytes([pad_len]) * pad_len
        encrypted = base64.b64encode(cipher.encrypt(plaintext)).decode()
        return encrypted

    def get_signature(self, timestamp: str, nonce: str, encrypt: str) -> str:
        raw = "".join(sorted([self.token, timestamp, nonce, encrypt]))
        return hashlib.sha1(raw.encode()).hexdigest()


def create_jwt_token(user_id: str, role: str) -> str:
    import jwt as pyjwt
    from datetime import datetime, timedelta
    settings = get_settings()
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=settings.session_ttl_hours),
        "iat": datetime.utcnow(),
    }
    return pyjwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_jwt_token(token: str) -> dict:
    import jwt as pyjwt
    settings = get_settings()
    return pyjwt.decode(token, settings.secret_key, algorithms=["HS256"])
