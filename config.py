"""Unified settings loader for local (.env) and Streamlit Cloud (st.secrets)."""

import os
from dotenv import load_dotenv

load_dotenv()


def get_setting(name: str, default: str = "") -> str:
    """Read a setting from environment variables (.env) or Streamlit st.secrets."""
    value = os.getenv(name, "").strip()
    if value:
        return value

    try:
        import streamlit as st

        secret_val = st.secrets.get(name, "")
        if secret_val:
            return str(secret_val).strip()
    except Exception:
        pass

    return default


def missing_required_settings(required_keys: list[str]) -> list[str]:
    """Return any required setting keys that are missing or still placeholders."""
    missing: list[str] = []
    for key in required_keys:
        val = get_setting(key)
        if not val or val.startswith("your_"):
            missing.append(key)
    return missing
