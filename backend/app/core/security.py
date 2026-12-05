"""Password hashing with Argon2id (SRDS security requirement, D-10).

Argon2id is deliberately slow and memory-hungry, so a stolen database cannot be cracked
quickly. We store only the hash; the plain password is never saved or logged.
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher()  # argon2-cffi defaults to the Argon2id variant


def hash_password(plain: str) -> str:
    return _hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, plain)
    except (VerificationError, InvalidHashError):
        return False
