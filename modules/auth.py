
"""ResumeIQ authentication: signup, login and password reset."""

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


# --------------------------------------------------
# PASSWORD AND EMAIL HELPERS
# --------------------------------------------------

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


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

def _set_page(page):
    st.session_state["auth_page"] = page
    st.session_state["auth_navigation"] = {
        "Login": "Login",
        "Signup": "Create Account",
        "Forgot": "Forgot Password",
    }[page]


def _sync_navigation():
    selected = st.session_state.get("auth_navigation", "Login")
    mapping = {
        "Login": "Login",
        "Create Account": "Signup",
        "Forgot Password": "Forgot",
    }
    st.session_state["auth_page"] = mapping.get(selected, "Login")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

def _show_login():
    st.markdown(
        "<div class='auth-eyebrow'>WELCOME BACK</div>",
        unsafe_allow_html=True,
    )
    st.markdown("## Sign in to ResumeIQ")
    st.caption("Continue to your personal AI resume workspace.")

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


# --------------------------------------------------
# SIGNUP
# --------------------------------------------------

def _show_signup():
    st.markdown(
        "<div class='auth-eyebrow'>CREATE YOUR WORKSPACE</div>",
        unsafe_allow_html=True,
    )
    st.markdown("## Create Your Account")
    st.caption("Create your personal ResumeIQ workspace.")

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
                st.success("Account created successfully! Please log in.")
                _set_page("Login")
                st.rerun()
            except Exception:
                st.error("We couldn't create your account. Please try again.")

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
# FORGOT PASSWORD
# --------------------------------------------------

def _show_forgot_password():
    st.markdown(
        "<div class='auth-eyebrow'>ACCOUNT RECOVERY</div>",
        unsafe_allow_html=True,
    )
    st.markdown("## Reset Your Password")
    st.caption("Receive a one-time code at your registered email address.")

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
            "Account Email",
            key="reset_email_input",
        )
        code = st.text_input("6-digit Reset Code", max_chars=6)
        new_password = st.text_input("New Password", type="password")
        confirm = st.text_input("Confirm New Password", type="password")

        reset = st.form_submit_button(
            "Update Password",
            use_container_width=True,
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
            record = database.get_valid_reset(token_hash, now)

            if not record or record["user_id"] != user["id"]:
                st.error("The reset code is invalid or expired.")
            else:
                database.update_password(
                    user["id"],
                    _hash_password(new_password),
                    record["id"],
                )
                st.success("Password updated. Please log in.")
                _set_page("Login")
                st.rerun()


# --------------------------------------------------
# AUTHENTICATION PAGE
# --------------------------------------------------

def require_login():
    database.initialize_database()

    if st.session_state.get("authenticated_user"):
        return True

    if "auth_page" not in st.session_state:
        st.session_state["auth_page"] = "Login"

    page = st.session_state["auth_page"]

    page_to_navigation = {
        "Login": "Login",
        "Signup": "Create Account",
        "Forgot": "Forgot Password",
    }

    if "auth_navigation" not in st.session_state:
        st.session_state["auth_navigation"] = page_to_navigation.get(
            page, "Login"
        )

    # Authentication page styling.
    # These styles are deliberately scoped to this page.
    st.markdown(
        """
        <style>
        .stApp {
            background: #F6F0E7 !important;
        }

        [data-testid="stMain"] .block-container {
            max-width: 1200px !important;
            padding-top: 1.2rem !important;
            padding-bottom: 1.2rem !important;
        }

        .auth-left-panel {
            height: 540px;
            box-sizing: border-box;
            background: #702D3B;
            color: #FFF8EE;
            border-radius: 4px;
            padding: 42px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }

        .auth-left-panel .brand {
            font-size: 19px;
            font-weight: 700;
            color: #FFF8EE;
        }

        .auth-left-panel .headline {
            color: #FFF8EE;
            font-size: 29px;
            line-height: 1.25;
            font-weight: 700;
            margin-bottom: 22px;
        }

        .auth-left-panel .features {
            color: #FFF8EE;
            font-size: 14px;
            line-height: 2.5;
        }

        .auth-left-panel .footer {
            color: #FFF8EE;
            font-size: 11px;
        }

        /* The right-hand authentication card */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFEFC !important;
            border: 1px solid #E9DFD2 !important;
            border-radius: 16px !important;
            box-shadow: 0 10px 30px rgba(70,35,45,.07);
            min-height: 540px;
            box-sizing: border-box;
            padding: 22px 24px !important;
        }

        /* Navigation tabs */
        div[data-testid="stRadio"] > label {
            display: none;
        }

        div[data-testid="stRadio"] [role="radiogroup"] {
            display: flex;
            flex-direction: row;
            justify-content: space-between;
            gap: 12px;
        }

        div[data-testid="stRadio"] [role="radiogroup"] label {
            font-size: 12px !important;
            color: #59434A !important;
            padding: 5px 4px 10px !important;
            border-radius: 0 !important;
            border-bottom: 2px solid transparent;
        }

        div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {
            color: #702D3B !important;
            border-bottom: 2px solid #702D3B !important;
            font-weight: 700 !important;
        }

        div[data-testid="stRadio"] [role="radiogroup"] label > div:first-child {
            display: none !important;
        }

        /* Login and signup submit buttons */
        div[data-testid="stFormSubmitButton"] button {
            background: #702D3B !important;
            color: #FFF8EE !important;
            -webkit-text-fill-color: #FFF8EE !important;
            border: none !important;
            border-radius: 8px !important;
            min-height: 42px;
            font-weight: 600;
        }

        div[data-testid="stFormSubmitButton"] button p {
            color: #FFF8EE !important;
            -webkit-text-fill-color: #FFF8EE !important;
        }

        /* Small text-style account switch link */
        .auth-switch-text {
            text-align: center;
            color: #59434A;
            font-size: 13px;
            margin-top: 14px;
            margin-bottom: 0;
        }

        div[data-testid="stButton"] button {
            background: transparent !important;
            color: #702D3B !important;
            -webkit-text-fill-color: #702D3B !important;
            border: none !important;
            text-decoration: underline;
            padding: 2px 0 !important;
            min-height: 28px;
            font-weight: 600;
        }

        div[data-testid="stButton"] button p {
            color: #702D3B !important;
            -webkit-text-fill-color: #702D3B !important;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.15, 1], gap="large")

    # LEFT: BRAND PANEL
    with left:
        left_panel = (
            "<div class='auth-left-panel'>"
            "<div class='brand'>✦ ResumeIQ</div>"
            "<div>"
            "<div class='headline'>"
            "Your Career. Analyzed.<br>"
            "Your Next Move.<br>"
            "Defined."
            "</div>"
            "<div class='features'>"
            "<div>● &nbsp; Instant resume analysis with a clear score</div>"
            "<div>● &nbsp; Spot skill gaps for the roles you want</div>"
            "<div>● &nbsp; Download a polished PDF report</div>"
            "</div>"
            "</div>"
            "<div class='footer'>Built to help you land the interview.</div>"
            "</div>"
        )

        st.markdown(left_panel, unsafe_allow_html=True)

    # RIGHT: WHITE AUTHENTICATION CARD
    with right:
        with st.container(border=True):

            st.radio(
                "Authentication",
                ["Login", "Create Account", "Forgot Password"],
                key="auth_navigation",
                horizontal=True,
                label_visibility="collapsed",
                on_change=_sync_navigation,
            )

            st.markdown("---")

            current_page = st.session_state.get("auth_page", "Login")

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
    st.session_state.pop("authenticated_user", None)
    st.session_state.pop("analysis_result", None)
    st.session_state.pop("resume_name", None)
    st.session_state.pop("job_description", None)
    st.session_state["auth_page"] = "Login"
    st.session_state["auth_navigation"] = "Login"
    st.rerun()
