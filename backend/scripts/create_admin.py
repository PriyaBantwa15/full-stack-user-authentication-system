"""Create or promote an administrator user for local development and RBAC testing.

Usage:
    python -m scripts.create_admin --email admin@example.com --password "AdminPassword123"
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import UserRole
from app.repositories.user_repository import UserRepository


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin user.")
    parser.add_argument("--email", required=True, help="Admin email address")
    parser.add_argument("--name", default="System Admin", help="Admin display name")
    parser.add_argument("--password", required=True, help="Admin password (min 8 chars)")
    args = parser.parse_args()

    with SessionLocal() as db:
        repo = UserRepository(db)
        existing = repo.get_by_email(args.email)
        if existing is not None:
            existing.role = UserRole.ADMIN.value
            existing.is_verified = True
            existing.hashed_password = hash_password(args.password)
            repo.save(existing)
            db.commit()
            print(f"Promoted existing user '{existing.email}' to verified admin.")
            return

        user = repo.create(
            name=args.name,
            email=args.email,
            hashed_password=hash_password(args.password),
            role=UserRole.ADMIN.value,
            is_verified=True,
        )
        db.commit()
        print(f"Created verified admin user '{user.email}' (id={user.id}).")


if __name__ == "__main__":
    main()
