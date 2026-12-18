"""Generate local configuration without replacing existing settings."""

import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def setup(root: Path) -> None:
    private = root / ".env"
    public = root / "frontend" / ".env.local"
    if not private.exists():
        contents = (root / ".env.example").read_text(encoding="utf-8")
        for key in ("POSTGRES_PASSWORD", "DB_PASSWORD"):
            contents = contents.replace(f"{key}=\n", f"{key}={secrets.token_hex(32)}\n")
        with private.open("x", encoding="utf-8") as out:
            out.write(contents)
    if not public.exists():
        with public.open("x", encoding="utf-8") as out:
            out.write(public.with_name(".env.example").read_text(encoding="utf-8"))


if __name__ == "__main__":
    setup(ROOT)
    print("Local configuration files are present. Existing files were preserved.")
