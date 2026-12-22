"""Initialize or update the local Chinar Hospitality administrator account.

Never hardcodes passwords in source code. Prompts interactively for a password
or reads ADMIN_INITIAL_PASSWORD from environment for scripted disposable tests.
"""

import argparse
import os
import re
from getpass import getpass

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import Settings
from app.database import open_engine


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", default="admin")
    parser.add_argument("--email", default="admin@chinarhospitality.local")
    parser.add_argument("--display-name", default="Chinar Administrator")
    parser.add_argument("--role", default="administrator", choices=("administrator",))
    args = parser.parse_args()

    username = args.username.strip().lower()
    email = args.email.strip().lower()
    if not re.fullmatch(r"[a-z0-9._-]{3,64}", username):
        raise SystemExit("Invalid username format.")
    if "@" not in email:
        raise SystemExit("Invalid email address.")

    password = os.environ.get("ADMIN_INITIAL_PASSWORD")
    if not password:
        password = getpass("Administrator password (min 12 characters): ")
        confirm = getpass("Confirm administrator password: ")
        if password != confirm:
            raise SystemExit("Passwords do not match.")
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters.")

    pw_hash = hash_password(password)
    cfg = Settings()
    engine = open_engine(cfg)
    try:
        with Session(engine, autobegin=False) as s, s.begin():
            existing = s.scalar(
                text("SELECT id FROM admin_user WHERE lower(username)=:u OR lower(email)=:e"),
                {"u": username, "e": email},
            )
            if existing:
                s.execute(
                    text(
                        """UPDATE admin_user
                           SET display_name=:d, role=:r, password_hash=:p,
                               is_active=true, failed_attempts=0, locked_until=NULL
                           WHERE id=:id"""
                    ),
                    {
                        "id": existing,
                        "d": args.display_name.strip(),
                        "r": args.role,
                        "p": pw_hash,
                    },
                )
                print(f"Updated administrator '{username}' ({email}).")
            else:
                s.execute(
                    text(
                        "INSERT INTO admin_user "
                        "(username, email, display_name, role, password_hash) "
                        "VALUES (:u, :e, :d, :r, :p)"
                    ),
                    {
                        "u": username,
                        "e": email,
                        "d": args.display_name.strip(),
                        "r": args.role,
                        "p": pw_hash,
                    },
                )
                print(f"Created administrator '{username}' ({email}).")
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
