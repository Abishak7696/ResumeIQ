
import streamlit as st
import hashlib
import secrets
import re
import hmac
import os
import smtplib

from email.message import EmailMessage
from datetime import datetime, timedelta, timezone
from modules import database


# =====================================================
# PASSWORD SECURITY
# =====================================================

def hash_password(password):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), 310000
    ).hex()
    return f"{salt}${hashed}"


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")
        new_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), 310000
        ).hex()
        return hmac.compare_digest(new_hash, original_hash)
    except (ValueError, AttributeError):
        return False


def valid_email(email):
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


# =====================================================
# CREATE ACCOUNT
# =====================================================

def create_account(name, email, password):
    if not name.strip():
        return False, "Please enter your full name."

    email = email.strip().lower()

    if not valid_email(email):
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    conn = database.get_connection()

    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()

        if existing:
            return False, "An account with this email already exists."

        conn.execute(
            """
            INSERT INTO users (email, full_name, password_hash)
            VALUES (?, ?, ?)
            """,
            (email, name.strip(), hash_password(password))
        )
        conn.commit()
        return True, "Account created successfully! Please log in."

    except Exception:
        conn.rollback()
        return False, "Unable to create account. Please try again."

    finally:
        conn.close()


# =====================================================
# LOGIN
# =====================================================

def login_user(email, password):
    email = email.strip().lower()
    conn = database.get_connection()

    try:
        user = conn.execute(
            """
            SELECT id, email, full_name, password_hash
            FROM users WHERE email = ?
            """,
            (email,)
        ).fetchone()

        if not user or not verify_password(password, user[3]):
            return None

        return {
            "id": user[0],
            "email": user[1],
            "full_name": user[2]
        }

    finally:
        conn.close()


# =====================================================
# LOGOUT
# =====================================================

def logout():
    st.session_state.pop("authenticated_user", None)
    st.rerun()


# =====================================================
# SEND RESET EMAIL
# =====================================================

def send_reset_email(email):
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_from = os.getenv("SMTP_FROM") or smtp_username

    if not all([smtp_host, smtp_username, smtp_password, smtp_from]):
        return False, "Email settings are not configured in your .env file."

    conn = database.get_connection()

    try:
        user = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            (email.strip().lower(),)
        ).fetchone()

        if not user:
            return True, "If the account exists, a reset code will be sent."

        token = str(secrets.randbelow(900000) + 100000)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        expires = (
            datetime.now(timezone.utc) + timedelta(minutes=30)
        ).isoformat()

        conn.execute(
            """
            INSERT INTO password_resets
            (user_id, token_hash, expires_at, used)
            VALUES (?, ?, ?, 0)
            """,
            (user[0], token_hash, expires)
        )
        conn.commit()

        message = EmailMessage()
        message["Subject"] = "ResumeIQ Password Reset"
        message["From"] = smtp_from
        message["To"] = email
        message.set_content(
            f"Your ResumeIQ password reset code is: {token}\n\n"
            "This code expires in 30 minutes."
        )

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_username, smtp_password)
            server.send_message(message)

        return True, "Reset code sent to your email."

    except Exception:
        conn.rollback()
        return False, "Unable to send reset email. Check your email settings."

    finally:
        conn.close()


# =====================================================
# RESET PASSWORD
# =====================================================

def reset_password(email, token, new_password):
    if len(new_password) < 8:
        return False, "Password must contain at least 8 characters."

    conn = database.get_connection()

    try:
        user = conn.execute(
            "SELECT id FROM users WHERE email = ?",
            (email.strip().lower(),)
        ).fetchone()

        if not user:
            return False, "Invalid email or reset code."

        reset = conn.execute(
            """
            SELECT id, token_hash, expires_at
            FROM password_resets
            WHERE user_id = ? AND used = 0
            ORDER BY id DESC LIMIT 1
            """,
            (user[0],)
        ).fetchone()

        if not reset:
            return False, "Invalid or expired reset code."

        submitted_hash = hashlib.sha256(token.strip().encode()).hexdigest()

        if not hmac.compare_digest(submitted_hash, reset[1]):
            return False, "Invalid or expired reset code."

        expiry = datetime.fromisoformat(reset[2])

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if datetime.now(timezone.utc) > expiry:
            return False, "Reset code has expired."

        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), user[0])
        )
        conn.execute(
            "UPDATE password_resets SET used = 1 WHERE id = ?",
            (reset[0],)
        )
        conn.commit()

        return True, "Password changed successfully."

    except Exception:
        conn.rollback()
        return False, "Unable to reset password. Please try again."

    finally:
        conn.close()


# =====================================================
# RESUMEIQ AUTHENTICATION PAGE
# =====================================================

def require_login():

    if st.session_state.get("authenticated_user"):
        return True

    database.initialize_database()

    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;500;600;700;800&display=swap');

    :root {
        --cream: #F5EFE6;
        --maroon: #6B2D3A;
        --hover: #8A3B4B;
        --gold: #C9A66B;
        --text: #2B1A1E;
        --muted: #6F5A5F;
    }

    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        background: #F5EFE6 !important;
        color: #2B1A1E !important;
        font-family: 'Source Sans 3', sans-serif !important;
    }

    [data-testid="stSidebar"],
    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    footer, #MainMenu {
        display: none !important;
    }

    .block-container {
        margin-left: 45vw !important;
        width: 55vw !important;
        max-width: none !important;
        padding: 6vh 5vw !important;
        box-sizing: border-box !important;
    }

    /* LEFT MAROON PANEL */

    .resumeiq-left-panel {
        position: fixed;
        inset: 0 auto 0 0;
        width: 45vw;
        height: 100vh;
        box-sizing: border-box;
        padding: 64px;
        background: #6B2D3A;
        color: #F5EFE6;
        z-index: 999;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        font-family: 'Source Sans 3', sans-serif;
    }

    .resumeiq-logo {
        font-size: 28px;
        font-weight: 800;
        color: #F5EFE6;
    }

    .resumeiq-middle {
        margin-top: auto;
        margin-bottom: auto;
    }

    .resumeiq-heading {
        font-size: 44px;
        line-height: 1.16;
        font-weight: 800;
        color: #F5EFE6;
        margin-bottom: 28px;
    }

    .resumeiq-features {
        display: flex;
        flex-direction: column;
        gap: 15px;
        font-size: 16px;
        color: #F5EFE6;
    }

    .resumeiq-feature {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .resumeiq-dot {
        width: 8px;
        height: 8px;
        min-width: 8px;
        border-radius: 50%;
        background: #C9A66B;
    }

    .resumeiq-footer {
        color: #E9DAD4;
        font-size: 13px;
    }

    /* WHITE CARD */

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) {
        background: #FFFFFF !important;
        border: none !important;
        border-radius: 16px !important;
        padding: 40px !important;
        width: 100% !important;
        max-width: 440px !important;
        margin: 0 auto !important;
        box-sizing: border-box !important;
        box-shadow: 0 15px 45px rgba(107,45,58,.12) !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) h3 {
        color: #2B1A1E !important;
        font-size: 27px !important;
        font-weight: 800 !important;
    }

    /* TABS */

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) [data-baseweb="tab-list"] {
        gap: 18px !important;
        border-bottom: 1px solid #EEE7DF !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) button[data-baseweb="tab"] {
        color: #6F5A5F !important;
        font-size: 14px !important;
        font-weight: 600 !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) button[data-baseweb="tab"][aria-selected="true"] {
        color: #6B2D3A !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) [data-baseweb="tab-highlight"] {
        background-color: #6B2D3A !important;
        height: 3px !important;
    }

    /* INPUTS */

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) .stTextInput label {
        color: #2B1A1E !important;
        font-weight: 600 !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) .stTextInput input {
        height: 48px !important;
        background: #FBF8F3 !important;
        border: 1px solid #D9CDBB !important;
        border-radius: 10px !important;
        color: #2B1A1E !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) .stTextInput input:focus {
        border-color: #6B2D3A !important;
        box-shadow: 0 0 0 2px rgba(201,166,107,.35) !important;
    }

    /* STRONG BUTTON OVERRIDE: ALL AUTH BUTTONS */

    .stApp div[data-testid="stButton"] > button,
    .stApp div[data-testid="stButton"] button[data-testid^="stBaseButton"],
    .stApp button[data-testid="stBaseButton-primary"],
    .stApp button[data-testid="stBaseButton-secondary"] {
        background: #6B2D3A !important;
        background-color: #6B2D3A !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        border: 2px solid #6B2D3A !important;
        border-radius: 10px !important;
        width: 100% !important;
        min-height: 52px !important;
        height: 52px !important;
        font-size: 15px !important;
        font-weight: 700 !important;
        box-shadow: none !important;
    }

    .stApp div[data-testid="stButton"] > button *,
    .stApp button[data-testid^="stBaseButton"] *,
    .stApp div[data-testid="stButton"] > button p,
    .stApp div[data-testid="stButton"] > button span {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-weight: 700 !important;
    }

    .stApp div[data-testid="stButton"] > button:hover,
    .stApp button[data-testid^="stBaseButton"]:hover {
        background: #8A3B4B !important;
        background-color: #8A3B4B !important;
        border-color: #8A3B4B !important;
    }

    .auth-signup-footer {
        text-align: center;
        font-size: 13px;
        color: #6F5A5F;
        padding-top: 8px;
    }

    .auth-signup-footer strong {
        color: #6B2D3A;
        text-decoration: underline;
    }

    /* MOBILE */

    @media screen and (max-width: 820px) {
        .resumeiq-left-panel {
            position: relative;
            width: 100%;
            height: auto;
            min-height: 390px;
            padding: 30px;
        }

        .resumeiq-heading {
            font-size: 32px;
        }

        .resumeiq-middle {
            margin-top: 45px;
            margin-bottom: 45px;
        }

        .block-container {
            margin-left: 0 !important;
            width: 100% !important;
            padding: 30px 18px !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"]:has(.auth-marker) {
            padding: 24px !important;
        }
    }
    </style>
    """, unsafe_allow_html=True)

    left_panel = """<div class="resumeiq-left-panel"><div class="resumeiq-logo">ResumeIQ</div><div class="resumeiq-middle"><div class="resumeiq-heading">Your Career.<br>Analyzed.<br>Your Next Move.<br>Defined.</div><div class="resumeiq-features"><div class="resumeiq-feature"><span class="resumeiq-dot"></span><span>Instant resume analysis with a clear score</span></div><div class="resumeiq-feature"><span class="resumeiq-dot"></span><span>Spot skill gaps for the roles you want</span></div><div class="resumeiq-feature"><span class="resumeiq-dot"></span><span>Download a polished PDF report</span></div></div></div><div class="resumeiq-footer">Built to help you land the interview.</div></div>"""

    st.markdown(left_panel, unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<span class="auth-marker"></span>', unsafe_allow_html=True)

        login_tab, signup_tab, reset_tab = st.tabs([
            "Login", "Create Account", "Forgot Password"
        ])

        with login_tab:
            st.markdown("### Welcome Back")
            st.caption("Log in to continue your career journey.")

            email = st.text_input(
                "Email Address",
                placeholder="you@example.com",
                key="login_email"
            )
            password = st.text_input(
                "Password",
                placeholder="Enter your password",
                type="password",
                key="login_password"
            )

            if st.button("Login", use_container_width=True, key="auth_login"):
                user = login_user(email, password)
                if user:
                    st.session_state["authenticated_user"] = user
                    st.rerun()
                else:
                    st.error("Incorrect email or password.")

        with signup_tab:
            st.markdown("### Create Your Account")
            st.caption("Start your smarter career journey.")

            name = st.text_input(
                "Full Name", placeholder="Jane Doe", key="signup_name"
            )
            email = st.text_input(
                "Email Address",
                placeholder="you@example.com",
                key="signup_email"
            )
            password = st.text_input(
                "Create Password",
                placeholder="At least 8 characters",
                type="password",
                key="signup_password"
            )
            confirm = st.text_input(
                "Confirm Password",
                placeholder="Re-enter password",
                type="password",
                key="signup_confirm"
            )

            if st.button(
                "Create Account",
                use_container_width=True,
                key="auth_signup"
            ):
                if password != confirm:
                    st.error("Passwords do not match.")
                else:
                    success, message = create_account(name, email, password)
                    if success:
                        st.success(message)
                    else:
                        st.error(message)

            st.markdown(
                '<div class="auth-signup-footer">'
                'Already have an account? <strong>Log in</strong>'
                '</div>',
                unsafe_allow_html=True
            )

        with reset_tab:
            st.markdown("### Forgot Password")
            st.caption("Recover access to your account.")

            email = st.text_input(
                "Registered Email",
                placeholder="you@example.com",
                key="reset_email"
            )

            if st.button(
                "Send Reset Code",
                use_container_width=True,
                key="auth_send_reset"
            ):
                success, message = send_reset_email(email)
                if success:
                    st.success(message)
                else:
                    st.error(message)

            token = st.text_input(
                "Six-Digit Reset Code", key="reset_token"
            )
            new_password = st.text_input(
                "New Password",
                type="password",
                key="new_password"
            )

            if st.button(
                "Reset Password",
                use_container_width=True,
                key="auth_reset_password"
            ):
                success, message = reset_password(
                    email, token, new_password
                )
                if success:
                    st.success(message)
                else:
                    st.error(message)

    return False
