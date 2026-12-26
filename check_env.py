"""Quick environment check for CampusPing Step 0."""

import sys
from pathlib import Path


def is_venv_active() -> bool:
    return sys.prefix != sys.base_prefix
    


def main() -> None:
    print(f"Python version : {sys.version.split()[0]}")
    print(f"Python path    : {sys.executable}")
    print(f"Project root   : {Path(__file__).resolve().parent}")
    print(f".env ignored?  : {'.env' in Path('.gitignore').read_text(encoding='utf-8')}")

    try:
        active = is_venv_active()
        print(f"Venv active?   : {active}")
    except NotImplementedError as exc:
        print(f"Venv active?   : {exc}")


if __name__ == "__main__":
    main()
