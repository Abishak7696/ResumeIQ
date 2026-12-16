
"""Signup, login, logout and password reset for ResumeIQ."""

import hashlib
import hmac
import os
import re
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from textwrap import dedent

import streamlit as st
from modules import database

PBKDF2_ITERATIONS = 310_000


def _hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_password(password, stored):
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


def _valid_email(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()))


def _send_reset_email(email, token):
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
        "Enter this code within 30 minutes."
    )

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(message)


def _go_to(page):
    st.session_state["auth_page"] = page
    st.session_state["auth_navigation"] = {
        "Login": "Login",
        "Signup": "Create Account",
        "Forgot": "Forgot Password",
    }[page]
    st.rerun()


def _show_login():
    st.markdown("### Welcome Back")
    st.markdown("## Sign in to ResumeIQ")
    st.caption("Continue to your personal AI resume workspace.")

    with st.form("login_form"):
        email = st.text_input(
            "Email Address", placeholder="you@example.com"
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
            st.session_state.pop("auth_navigation", None)
            st.rerun()
        else:
            st.error("Email or password is incorrect.")


def _show_signup():
    st.markdown("## Create Your Account")

    with st.form("signup_form"):
        full_name = st.text_input("Full Name", placeholder="Jane Doe")
        email = st.text_input(
            "Email Address", placeholder="you@example.com"
        )
        password = st.text_input(
            "Create Password",
            type="password",
            placeholder="At least 8 characters",
        )
        confirm = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Re-enter password",
        )

        submitted = st.form_submit_button(
            "Create Account", use_container_width=True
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
                    email, full_name, _hash_password(password)
                )
                st.success("Account created successfully! Please log in.")
                _go_to("Login")
            except Exception:
                st.error("We couldn't create your account. Please try again.")

    st.markdown(
        "<p class='auth-login-link'>Already have an account?</p>",
        unsafe_allow_html=True,
    )
    if st.button("Log in", key="signup_login_link"):
        _go_to("Login")


def _show_forgot_password():
    st.markdown("## Forgot Password")
    st.caption("Receive a one-time code at your registered email address.")

    with st.form("request_reset_form"):
        email = st.text_input(
            "Account Email", placeholder="you@example.com"
        )
        request = st.form_submit_button(
            "Send Reset Code", use_container_width=True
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
            "Account Email", key="reset_email_input"
        )
        code = st.text_input("6-digit Reset Code", max_chars=6)
        new_password = st.text_input("New Password", type="password")
        confirm = st.text_input("Confirm New Password", type="password")

        reset = st.form_submit_button(
            "Update Password", use_container_width=True
        )

    if reset:
        user = database.get_user_by_email(email_again)

        if not user or not re.fullmatch(r"\d{6}", code):
            st.error("The email or reset code is invalid or expired.")
        elif len(new_password) < 8:
            st.error("The password must contain at least 8 characters.")
        elif new_password != confirm:
            st.error("The passwords do not match.")
        else:
            token_hash = hashlib.sha256(code.encode()).hexdigest()
            now = datetime.now(timezone.utc).isoformat()
            record = database.get_valid_reset(token_hash, now)

            if not record or record["user_id"] != user["id"]:
                st.error("The reset code is invalid or expired.")
            else:
                database.update_password(
                    user["id"], _hash_password(new_password), record["id"]
                )
                st.success("Password updated. Please log in.")
                _go_to("Login")


def require_login():
    """Display the ResumeIQ authentication screen."""

    database.initialize_database()

    if st.session_state.get("authenticated_user"):
        return True

    if "auth_page" not in st.session_state:
        st.session_state["auth_page"] = "Login"

    page_to_navigation = {
        "Login": "Login",
        "Signup": "Create Account",
        "Forgot": "Forgot Password",
    }

    if "auth_navigation" not in st.session_state:
        st.session_state["auth_navigation"] = page_to_navigation.get(
            st.session_state["auth_page"], "Login"
        )

    st.markdown(
        dedent("""
        <style>
        .stApp {
            background: #F5EFE5;
        }

        [data-testid="stMain"] .block-container {
            max-width: 1150px;
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }

        .auth-left-panel {
            box-sizing: border-box;
            height: 540px;
            background: #702D3B;
            color: #FFF8EE;
            border-radius: 4px;
            padding: 42px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }

        .auth-left-panel h3,
        .auth-left-panel h2,
        .auth-left-panel p {
            color: #FFF8EE !important;
        }

        .auth-left-panel h3 {
            font-size: 18px;
            margin: 0;
        }

        .auth-left-panel h2 {
            font-size: 29px;
            line-height: 1.25;
            margin-bottom: 20px;
        }

        .auth-features {
            font-size: 14px;
            line-height: 2.5;
        }

        /* Right white card */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            box-sizing: border-box;
            height: 540px;
            background: #FFFEFC;
            border: 1px solid #E9DFD2;
            border-radius: 16px;
            box-shadow: 0 10px 30px rgba(70,35,45,.07);
            padding: 22px;
        }

        /* Navigation: simple text tabs, not maroon buttons */
        div[role="radiogroup"] {
            display: flex;
            justify-content: space-between;
            gap: 8px;
        }

        div[role="radiogroup"] label {
            font-size: 12px;
            color: #59434A;
            padding: 5px 3px;
        }

        div[role="radiogroup"] label:has(input:checked) {
            color: #702D3B;
            border-bottom: 2px solid #702D3B;
            font-weight: 600;
        }

        div[role="radiogroup"] label > div:first-child {
            display: none;
        }

        div[data-testid="stFormSubmitButton"] > button {
            background: #702D3B;
            color: white;
            border: 1px solid #702D3B;
            border-radius: 8px;
            min-height: 42px;
        }

        div[data-testid="stButton"] > button {
            background: transparent;
            border: none;
            color: #702D3B;
            text-decoration: underline;
            min-height: 28px;
            padding: 0;
        }

        .auth-login-link {
            text-align: center;
            font-size: 13px;
            color: #59434A;
            margin-top: 12px;
            margin-bottom: 0;
        }
        </style>
        """),
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.05, 0.95], gap="large")

    with left:
        st.markdown(
            dedent("""
            <div class="auth-left-panel">
                <div>
                    <h3>ResumeIQ</h3>
                </div>

                <div>
                    <h2>
                        Your Career. Analyzed.<br>
                        Your Next Move.<br>
                        Defined.
                    </h2>

                    <div class="auth-features">
                        <div>● &nbsp; Instant resume analysis with a clear score</div>
                        <div>● &nbsp; Spot skill gaps for the roles you want</div>
                        <div>● &nbsp; Download a polished PDF report</div>
                    </div>
                </div>

                <div style="font-size:11px;">
                    Built to help you land the interview.
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    with right:
        with st.container(border=True):
            selected = st.radio(
                "Authentication",
                ["Login", "Create Account", "Forgot Password"],
                key="auth_navigation",
                horizontal=True,
                label_visibility="collapsed",
            )

            st.markdown("---")

            if selected == "Create Account":
                st.session_state["auth_page"] = "Signup"
                _show_signup()

            elif selected == "Forgot Password":
                st.session_state["auth_page"] = "Forgot"
                _show_forgot_password()

            else:
                st.session_state["auth_page"] = "Login"
                _show_login()

    return False


def logout():
    st.session_state.pop("authenticated_user", None)
    st.session_state.pop("analysis_result", None)
    st.session_state.pop("resume_name", None)
    st.session_state.pop("job_description", None)
    st.session_state["auth_page"] = "Login"
    st.session_state["auth_navigation"] = "Login"
    st.rerun()
