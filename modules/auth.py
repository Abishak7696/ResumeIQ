
"""Signup, login, logout and password reset for ResumeIQ."""

import hashlib
import hmac
import os
import re
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import streamlit as st

from modules import database

PBKDF2_ITERATIONS = 310_000


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False

        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(candidate.hex(), digest_hex)

    except (ValueError, TypeError):
        return False


def _valid_email(email: str) -> bool:
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()))


def _send_reset_email(email: str, token: str) -> None:
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", username).strip()

    if not all([host, username, password, sender]):
        raise RuntimeError(
            "Password reset email is not configured. "
            "Configure SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD "
            "and SMTP_FROM in your app secrets."
        )

    message = EmailMessage()
    message["Subject"] = "Reset your ResumeIQ password"
    message["From"] = sender
    message["To"] = email
    message.set_content(
        "We received a request to reset your ResumeIQ password.\n\n"
        f"Your one-time reset code is: {token}\n\n"
        "Enter this code on the Forgot Password screen within 30 minutes."
    )

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(message)


def _show_login():
    st.markdown("## Sign in to ResumeIQ")
    st.caption("Continue to your personal AI resume workspace.")

    with st.form("login_form"):
        email = st.text_input(
            "Email address", placeholder="you@example.com"
        )
        password = st.text_input(
            "Password", type="password", placeholder="Enter your password"
        )
        submitted = st.form_submit_button(
            "Login", use_container_width=True
        )

    if submitted:
        user = database.get_user_by_email(email)

        if user and _verify_password(password, user["password_hash"]):
            st.session_state["authenticated_user"] = {
                "id": user["id"],
                "email": user["email"],
                "full_name": user["full_name"],
            }
            st.session_state.pop("auth_page", None)
            st.rerun()
        else:
            st.error("Email or password is incorrect.")

    st.write("")
    if st.button(
        "Don't have an account? Create account",
        use_container_width=True,
        key="go_to_signup",
    ):
        st.session_state["auth_page"] = "Signup"
        st.rerun()

    if st.button(
        "Forgot password?",
        use_container_width=True,
        key="go_to_forgot",
    ):
        st.session_state["auth_page"] = "Forgot"
        st.rerun()


def _show_signup():
    st.markdown("## Create your account")
    st.caption("Create your personal ResumeIQ workspace.")

    with st.form("signup_form"):
        full_name = st.text_input("Full name", placeholder="Your name")
        email = st.text_input(
            "Email address", placeholder="you@example.com"
        )
        password = st.text_input(
            "Create password",
            type="password",
            help="Use at least 8 characters.",
        )
        confirm = st.text_input("Confirm password", type="password")

        submitted = st.form_submit_button(
            "Create account", use_container_width=True
        )

    if submitted:
        if not full_name.strip() or not email.strip() or not password:
            st.error("Please complete all fields.")

        elif not _valid_email(email):
            st.error("Enter a valid email address.")

        elif len(password) < 8:
            st.error("Your password must contain at least 8 characters.")

        elif password != confirm:
            st.error("The passwords do not match.")

        elif database.get_user_by_email(email):
            st.error("This email already has an account. Please log in.")

        else:
            try:
                database.create_user(
                    email,
                    full_name,
                    _hash_password(password),
                )
                st.success("Account created successfully!")
                st.session_state["auth_page"] = "Login"
                st.rerun()

            except Exception:
                st.error("We couldn't create your account. Please try again.")

    st.write("")
    if st.button(
        "Already have an account? Login",
        use_container_width=True,
        key="go_to_login",
    ):
        st.session_state["auth_page"] = "Login"
        st.rerun()


def _show_forgot_password():
    st.markdown("## Reset your password")
    st.caption("Receive a one-time code at your registered email address.")

    with st.form("request_reset_form"):
        email = st.text_input(
            "Account email", placeholder="you@example.com"
        )
        request = st.form_submit_button(
            "Send reset code", use_container_width=True
        )

    if request:
        user = database.get_user_by_email(email)

        if user:
            token = f"{secrets.randbelow(1_000_000):06d}"
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            expires = (
                datetime.now(timezone.utc) + timedelta(minutes=30)
            ).isoformat()

            try:
                _send_reset_email(user["email"], token)
                database.create_reset_record(
                    user["id"], token_hash, expires
                )
            except Exception as exc:
                st.error(str(exc))
                return

        st.success("If that account exists, a reset code has been sent.")

    with st.form("complete_reset_form"):
        email_again = st.text_input(
            "Account email", key="reset_email_input"
        )
        code = st.text_input("6-digit reset code", max_chars=6)
        new_password = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")

        reset = st.form_submit_button(
            "Update password", use_container_width=True
        )

    if reset:
        user = database.get_user_by_email(email_again)

        if not user or not re.fullmatch(r"\d{6}", code):
            st.error("The email or reset code is invalid or expired.")

        elif len(new_password) < 8:
            st.error("Your password must contain at least 8 characters.")

        elif new_password != confirm:
            st.error("The passwords do not match.")

        else:
            token_hash = hashlib.sha256(code.encode()).hexdigest()
            now = datetime.now(timezone.utc).isoformat()
            reset_record = database.get_valid_reset(token_hash, now)

            if not reset_record or reset_record["user_id"] != user["id"]:
                st.error("The reset code is invalid or expired.")
            else:
                database.update_password(
                    user["id"],
                    _hash_password(new_password),
                    reset_record["id"],
                )
                st.success("Password updated. Please log in.")
                st.session_state["auth_page"] = "Login"
                st.rerun()

    if st.button(
        "Back to Login",
        use_container_width=True,
        key="forgot_back_login",
    ):
        st.session_state["auth_page"] = "Login"
        st.rerun()


def require_login() -> bool:
    """Show the correct authentication page or allow signed-in users."""

    database.initialize_database()

    if st.session_state.get("authenticated_user"):
        return True

    st.markdown(
        """
        <div class="auth-shell">
            <div class="auth-brand">✦ ResumeIQ</div>
            <div class="auth-tagline">
                Your career. Analyzed. Your next move. Defined.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.session_state.get("auth_page", "Login")

    if page == "Signup":
        _show_signup()

    elif page == "Forgot":
        _show_forgot_password()

    else:
        _show_login()

    st.markdown(
        "<p class='auth-footer'>A smarter way to prepare for your next opportunity.</p>",
        unsafe_allow_html=True,
    )

    return False


def logout():
    st.session_state.pop("authenticated_user", None)
    st.session_state.pop("analysis_result", None)
    st.session_state.pop("resume_name", None)
    st.session_state.pop("job_description", None)
    st.session_state["auth_page"] = "Login"
    st.rerun()
