
"""Signup, login, logout and password reset for ResumeIQ."""

import hashlib
import hmac
import os
import re
import secrets
import smtplib
import textwrap

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import streamlit as st

from modules import database


PBKDF2_ITERATIONS = 310_000


# --------------------------------------------------
# PASSWORD SECURITY
# --------------------------------------------------

def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )

    return (
        f"pbkdf2_sha256${PBKDF2_ITERATIONS}"
        f"${salt.hex()}${digest.hex()}"
    )
