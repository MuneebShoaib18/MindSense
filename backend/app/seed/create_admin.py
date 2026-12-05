"""Create the first admin account, once. Safe to run on every start-up (does nothing if one exists).

Usage:  python -m app.seed.create_admin
Reads:  ADMIN_EMAIL, ADMIN_NAME, and the password from ADMIN_PASSWORD_FILE (a Docker secret).
The password is never committed, printed or logged.
"""

import os
import sys
from pathlib import Path

from sqlalchemy import select

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import User
from app.models.enums import AccountStatus, Role


def main() -> int:
    email = os.environ.get("ADMIN_EMAIL")
    name = os.environ.get("ADMIN_NAME", "MindSense Admin")
    pw_file = os.environ.get("ADMIN_PASSWORD_FILE", "/run/secrets/admin_password")

    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.role == Role.ADMIN).limit(1)):
            print("Admin already exists; nothing to do.")
            return 0
        if not email or not Path(pw_file).is_file():
            print("ADMIN_EMAIL or the admin password secret is missing; admin not created.", file=sys.stderr)
            return 1
        password = Path(pw_file).read_text().strip()
        if len(password) < 12:
            print("Admin password must be at least 12 characters.", file=sys.stderr)
            return 1
        db.add(
            User(
                full_name=name,
                email=email.lower(),
                password_hash=hash_password(password),
                role=Role.ADMIN,
                status=AccountStatus.ACTIVE,
            )
        )
        db.commit()
        print(f"Admin created for {email.lower()}.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
