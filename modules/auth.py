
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

        return hmac.compare_digest(
            candidate.hex(),
            digest_hex,
        )

    except (ValueError, TypeError):
        return False


def _valid_email(email: str) -> bool:
    return bool(
        re.fullmatch(
            r"[^\s@]+@[^\s@]+\.[^\s@]+",
            email.strip(),
        )
    )


# --------------------------------------------------
# PASSWORD RESET EMAIL
# --------------------------------------------------

def _send_reset_email(email: str, token: str) -> None:
    host = os.getenv("SMTP_HOST", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", username).strip()

    if not all([host, username, password, sender]):
        raise RuntimeError(
            "Password reset email is not configured. "
            "Configure SMTP_HOST, SMTP_USERNAME, "
            "SMTP_PASSWORD and SMTP_FROM in your app secrets."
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


# --------------------------------------------------
# PAGE NAVIGATION
# --------------------------------------------------

def _set_page(page: str):
    st.session_state["auth_page"] = page

    navigation = {
        "Login": "Login",
        "Signup": "Create Account",
        "Forgot": "Forgot Password",
    }

    st.session_state["auth_navigation"] = navigation[page]


def _sync_navigation():
    navigation = {
        "Login": "Login",
        "Create Account": "Signup",
        "Forgot Password": "Forgot",
    }

    selected = st.session_state.get(
        "auth_navigation",
        "Login",
    )

    st.session_state["auth_page"] = navigation.get(
        selected,
        "Login",
    )


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

def _show_login():

    st.markdown(
        "<div class='auth-eyebrow'>WELCOME BACK</div>",
        unsafe_allow_html=True,
    )

    st.markdown("## Sign in to ResumeIQ")

    st.caption(
        "Continue to your personal AI resume workspace."
    )

    with st.form("login_form"):

        email = st.text_input(
            "Email Address",
            placeholder="you@example.com",
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True,
        )

    if submitted:

        user = database.get_user_by_email(email)

        if user and _verify_password(
            password,
            user["password_hash"],
        ):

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


# --------------------------------------------------
# CREATE ACCOUNT PAGE
# --------------------------------------------------

def _show_signup():

    st.markdown(
        "<div class='auth-eyebrow'>CREATE YOUR WORKSPACE</div>",
        unsafe_allow_html=True,
    )

    st.markdown("## Create Your Account")

    st.caption(
        "Create your personal ResumeIQ workspace."
    )

    with st.form("signup_form"):

        full_name = st.text_input(
            "Full Name",
            placeholder="Jane Doe",
        )

        email = st.text_input(
            "Email Address",
            placeholder="you@example.com",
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
            "Create Account",
            use_container_width=True,
        )

    if submitted:

        if not full_name.strip() or not email.strip() or not password:
            st.error("Please complete all fields.")

        elif not _valid_email(email):
            st.error("Enter a valid email address.")

        elif len(password) < 8:
            st.error(
                "Your password must contain at least 8 characters."
            )

        elif password != confirm:
            st.error("The passwords do not match.")

        elif database.get_user_by_email(email):
            st.error(
                "This email already has an account. Please log in."
            )

        else:
            try:

                database.create_user(
                    email,
                    full_name,
                    _hash_password(password),
                )

                st.success(
                    "Account created successfully! Please log in."
                )

                _set_page("Login")
                st.rerun()

            except Exception:
                st.error(
                    "We couldn't create your account. Please try again."
                )

    st.markdown(
        "<p class='auth-switch-text'>Already have an account?</p>",
        unsafe_allow_html=True,
    )

    st.button(
        "Log in",
        key="signup_login_link",
        on_click=_set_page,
        args=("Login",),
        type="secondary",
    )


# --------------------------------------------------
# FORGOT PASSWORD PAGE
# --------------------------------------------------

def _show_forgot_password():

    st.markdown(
        "<div class='auth-eyebrow'>ACCOUNT RECOVERY</div>",
        unsafe_allow_html=True,
    )

    st.markdown("## Reset Your Password")

    st.caption(
        "Receive a one-time code at your registered email address."
    )

    with st.form("request_reset_form"):

        email = st.text_input(
            "Account Email",
            placeholder="you@example.com",
        )

        request = st.form_submit_button(
            "Send Reset Code",
            use_container_width=True,
        )

    if request:

        user = database.get_user_by_email(email)

        if user:

            token = f"{secrets.randbelow(1_000_000):06d}"

            token_hash = hashlib.sha256(
                token.encode()
            ).hexdigest()

            expires = (
                datetime.now(timezone.utc)
                + timedelta(minutes=30)
            ).isoformat()

            try:

                _send_reset_email(
                    user["email"],
                    token,
                )

                database.create_reset_record(
                    user["id"],
                    token_hash,
                    expires,
                )

            except Exception as exc:
                st.error(str(exc))
                return

        st.success(
            "If that account exists, a reset code has been sent."
        )

    with st.form("complete_reset_form"):

        email_again = st.text_input(
            "Account Email",
            key="reset_email_input",
        )

        code = st.text_input(
            "6-digit Reset Code",
            max_chars=6,
        )

        new_password = st.text_input(
            "New Password",
            type="password",
        )

        confirm = st.text_input(
            "Confirm New Password",
            type="password",
        )

        reset = st.form_submit_button(
            "Update Password",
            use_container_width=True,
        )

    if reset:

        user = database.get_user_by_email(email_again)

        if not user or not re.fullmatch(r"\d{6}", code):

            st.error(
                "The email or reset code is invalid or expired."
            )

        elif len(new_password) < 8:

            st.error(
                "The password must contain at least 8 characters."
            )

        elif new_password != confirm:

            st.error("The passwords do not match.")

        else:

            token_hash = hashlib.sha256(
                code.encode()
            ).hexdigest()

            now = datetime.now(timezone.utc).isoformat()

            record = database.get_valid_reset(
                token_hash,
                now,
            )

            if not record or record["user_id"] != user["id"]:

                st.error(
                    "The reset code is invalid or expired."
                )

            else:

                database.update_password(
                    user["id"],
                    _hash_password(new_password),
                    record["id"],
                )

                st.success(
                    "Password updated. Please log in."
                )

                _set_page("Login")
                st.rerun()


# --------------------------------------------------
# RESUMEIQ AUTHENTICATION DESIGN
# --------------------------------------------------

def require_login() -> bool:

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
        st.session_state["auth_navigation"] = (
            page_to_navigation.get(
                st.session_state["auth_page"],
                "Login",
            )
        )

    # ----------------------------------------------
    # DESIGN CSS
    # ----------------------------------------------

    st.markdown(
        """
        <style>

        /* Remove unnecessary top whitespace */

        [data-testid="stHeader"] {
            display: none !important;
        }

        [data-testid="stMain"] {
            padding-top: 0 !important;
        }

        [data-testid="stMain"] .block-container {
            padding-top: 0.5rem !important;
            max-width: 1400px !important;
        }

        /* Main left maroon panel */

        .auth-left-panel {
            background: linear-gradient(
                135deg,
                #542735,
                #702D3B
            );

            color: #FFF8EE;

            min-height: 690px;
            height: 100%;

            padding: 48px;

            border-radius: 5px;

            display: flex;
            flex-direction: column;
            justify-content: space-between;

            box-sizing: border-box;
        }

        .auth-left-panel .brand {
            color: #FFF8EE;
            font-size: 28px;
            font-weight: 700;
        }

        .auth-left-panel .headline {
            color: #FFF8EE;
            font-size: 30px;
            font-weight: 700;
            line-height: 1.35;
            margin-bottom: 28px;
        }

        .auth-left-panel .features {
            display: flex;
            flex-direction: column;
            gap: 18px;
            color: #F6E9DF;
            font-size: 15px;
        }

        .auth-left-panel .footer {
            color: #F6E9DF;
            font-size: 12px;
        }

        /* Right authentication panel */

        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFCF7;
            border: 1px solid #E7D9CA;
            border-radius: 16px;
            padding: 22px;
        }

        .auth-eyebrow {
            color: #8A4B59;
            font-size: 13px;
            font-weight: 700;
            letter-spacing: 1px;
            margin-bottom: 12px;
        }

        .auth-switch-text {
            color: #6B5553;
            font-size: 13px;
            margin-top: 12px;
            margin-bottom: 4px;
        }

        /* Beige and maroon buttons */

        .stButton > button[kind="primary"],
        .stFormSubmitButton > button {
            background-color: #702D3B !important;
            color: #FFF8EE !important;
            border: 1px solid #702D3B !important;
        }

        .stButton > button[kind="secondary"] {
            color: #702D3B !important;
            border-color: #702D3B !important;
            background-color: transparent !important;
        }

        /* Radio navigation */

        [data-testid="stRadio"] label {
            color: #5B343C !important;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

    # ----------------------------------------------
    # TWO-COLUMN AUTHENTICATION LAYOUT
    # ----------------------------------------------

    left, right = st.columns(
        [1.15, 1],
        gap="large",
    )

    # ----------------------------------------------
    # LEFT SIDE
    # ----------------------------------------------

    with left:

        left_panel_html = textwrap.dedent(
            """
            <div class="auth-left-panel">

                <div class="brand">
                    ✦ ResumeIQ
                </div>

                <div>

                    <div class="headline">
                        Your Career. Analyzed.<br>
                        Your Next Move.<br>
                        Defined.
                    </div>

                    <div class="features">

                        <div>
                            ● &nbsp; Instant resume analysis with a clear score
                        </div>

                        <div>
                            ● &nbsp; Spot skill gaps for the roles you want
                        </div>

                        <div>
                            ● &nbsp; Download a polished PDF report
                        </div>

                    </div>

                </div>

                <div class="footer">
                    Built to help you land the interview.
                </div>

            </div>
            """
        )

        st.markdown(
            left_panel_html,
            unsafe_allow_html=True,
        )

    # ----------------------------------------------
    # RIGHT SIDE
    # ----------------------------------------------

    with right:

        with st.container(border=True):

            st.radio(
                "Authentication",
                [
                    "Login",
                    "Create Account",
                    "Forgot Password",
                ],
                key="auth_navigation",
                horizontal=True,
                label_visibility="collapsed",
                on_change=_sync_navigation,
            )

            st.markdown("---")

            current_page = st.session_state.get(
                "auth_page",
                "Login",
            )

            if current_page == "Signup":

                _show_signup()

            elif current_page == "Forgot":

                _show_forgot_password()

            else:

                _show_login()

    return False


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

def logout():

    st.session_state.pop(
        "authenticated_user",
        None,
    )

    st.session_state.pop(
        "analysis_result",
        None,
    )

    st.session_state.pop(
        "resume_name",
        None,
    )

    st.session_state.pop(
        "job_description",
        None,
    )

    st.session_state["auth_page"] = "Login"
    st.session_state["auth_navigation"] = "Login"

    st.rerun()
