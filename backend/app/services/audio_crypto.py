"""AudioCrypto: per-file envelope encryption and cryptographic erasure (03 §8.3, D-42, D-45).

- Each recording gets its own random 256-bit data key and is encrypted with AES-256-GCM
  while it streams in; only ciphertext reaches `audio_store`.
- The data key is wrapped with the KEK (a Docker secret) and written ONLY to the RAM keystore
  (`audio_keys`, a tmpfs). Keys never go to PostgreSQL, Redis, logs or backups.
- Erasure destroys the key first. Without it the file can never be decrypted, so a leftover
  file or SSD remnant is useless.

File layout: b"MSA1" | 12-byte nonce | ciphertext | 16-byte GCM tag.
"""

import base64
import os
import uuid
from collections.abc import Iterable
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

MAGIC = b"MSA1"
TAG_LEN = 16


class AudioStorageError(Exception):
    """The audio store, keystore or KEK is not available."""


class AudioTooLarge(Exception):
    pass


def _kek() -> bytes:
    path = Path(get_settings().audio_kek_file)
    try:
        kek = base64.b64decode(path.read_text(encoding="utf-8-sig").strip())
    except (OSError, ValueError) as e:
        raise AudioStorageError("Audio key-encryption key is missing or unreadable.") from e
    if len(kek) != 32:
        raise AudioStorageError("Audio key-encryption key must be 32 bytes (base64).")
    return kek


def _dirs() -> tuple[Path, Path]:
    s = get_settings()
    store, keys = Path(s.audio_store_dir), Path(s.audio_keys_dir)
    for d in (store, keys):
        d.mkdir(parents=True, exist_ok=True)
    return store, keys


def _key_path(response_id: uuid.UUID) -> Path:
    return _dirs()[1] / f"{response_id}.key"


def encrypt_stream(response_id: uuid.UUID, chunks: Iterable[bytes], max_bytes: int) -> tuple[str, int]:
    """Encrypt chunks straight into a new file. Returns (path, plaintext size).

    Nothing is kept if the upload is too large or fails: the partial file and key are removed.
    """
    kek = _kek()
    store, _ = _dirs()
    data_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    path = store / f"{response_id}-{uuid.uuid4().hex}.enc"
    encryptor = Cipher(algorithms.AES(data_key), modes.GCM(nonce)).encryptor()
    encryptor.authenticate_additional_data(str(response_id).encode())
    size = 0
    try:
        with open(path, "wb") as out:
            out.write(MAGIC + nonce)
            for chunk in chunks:
                size += len(chunk)
                if size > max_bytes:
                    raise AudioTooLarge
                out.write(encryptor.update(chunk))
            out.write(encryptor.finalize() + encryptor.tag)
        _store_key(response_id, data_key, kek)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return str(path), size


def _store_key(response_id: uuid.UUID, data_key: bytes, kek: bytes) -> None:
    wrap_nonce = os.urandom(12)
    wrapped = AESGCM(kek).encrypt(wrap_nonce, data_key, str(response_id).encode())
    key_path = _key_path(response_id)
    tmp = key_path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(wrap_nonce + wrapped)
    os.replace(tmp, key_path)


def has_key(response_id: uuid.UUID) -> bool:
    return _key_path(response_id).is_file()


def decrypt(response_id: uuid.UUID, path: str) -> bytes:
    """Decrypt a recording into memory (the worker writes it only to /scratch). Fails once erased."""
    key_path = _key_path(response_id)
    if not key_path.is_file():
        raise AudioStorageError("No key for this recording: it was erased or lost on restart.")
    blob = key_path.read_bytes()
    data_key = AESGCM(_kek()).decrypt(blob[:12], blob[12:], str(response_id).encode())
    raw = Path(path).read_bytes()
    if raw[:4] != MAGIC:
        raise AudioStorageError("Not a MindSense audio file.")
    nonce, body = raw[4:16], raw[16:]
    return AESGCM(data_key).decrypt(nonce, body, str(response_id).encode())


def erase(response_id: uuid.UUID, path: str | None) -> None:
    """Cryptographic erasure: destroy the key FIRST, then delete the file. Safe to repeat."""
    _key_path(response_id).unlink(missing_ok=True)
    if path:
        try:
            Path(path).unlink(missing_ok=True)
        except OSError:
            pass  # key is already gone, so the leftover ciphertext is unreadable; the hourly job retries
