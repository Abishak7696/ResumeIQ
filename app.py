
import streamlit as st
from dotenv import load_dotenv

from modules.resume_parser import extract_resume_text
from modules.claude_service import analyze_resume
from modules.report_generator import create_pdf_report
from modules.database import initialize_database
from modules.auth import require_login, logout


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

load_dotenv()

st.set_page_config(
    page_title="ResumeIQ | AI Resume Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>

/* MAIN APPLICATION */

.stApp {
    background: #F6F0E7;
    color: #45232D;
}

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* HEADINGS AND TEXT */

h1, h2, h3, h4 {
    color: #542735 !important;
}

p, label, li {
    color: #59434A;
}

/* FLOATING ANIMATED BACKGROUND */

.floating-background {
    position: fixed;
    inset: 0;
    overflow: hidden;
    pointer-events: none;
    z-index: 0;
}

.float-icon {
    position: absolute;
    color: rgba(112, 45, 59, 0.10);
    font-size: 35px;
    animation: floatAround 16s infinite ease-in-out;
}

.icon1 { top: 15%; left: 5%; animation-delay: 0s; }
.icon2 { top: 30%; right: 8%; animation-delay: 2s; }
.icon3 { top: 65%; left: 10%; animation-delay: 4s; }
.icon4 { top: 80%; right: 15%; animation-delay: 1s; }
.icon5 { top: 45%; left: 85%; animation-delay: 3s; }
.icon6 { top: 8%; left: 75%; animation-delay: 5s; }

@keyframes floatAround {
    0%, 100% {
        transform: translateY(0px) rotate(0deg);
    }
    50% {
        transform: translateY(-35px) rotate(15deg);
    }
}

/* CONTENT LAYER */

[data-testid="stAppViewContainer"] {
    position: relative;
}

[data-testid="stMain"] {
    position: relative;
    z-index: 1;
}

/* HERO SECTION */

.hero {
    background: linear-gradient(120deg, #49212D, #843D50);
    padding: 42px 35px;
    border-radius: 22px;
    margin-bottom: 28px;
    box-shadow: 0 10px 30px rgba(73, 33, 45, 0.15);
}

.hero h1 {
    color: #FFF8EE !important;
    font-size: 39px;
    margin-bottom: 10px;
}

.hero p {
    color: #F1DFD5 !important;
    font-size: 16px;
}

/* SECTION CARDS */

.section-card {
    background: #FFFCF7;
    border: 1px solid #E7D9CA;
    padding: 24px;
    border-radius: 18px;
    min-height: 180px;
    box-shadow: 0 5px 18px rgba(74, 32, 45, 0.06);
}

.section-label {
    color: #8A4B59 !important;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
}

/* FILE UPLOADER */

[data-testid="stFileUploader"] {
    background: #FFFCF7;
    border: 1px dashed #A76C78;
    border-radius: 14px;
    padding: 14px;
}

/* TEXT AREA */

.stTextArea textarea {
    background: #FFFCF7 !important;
    border: 1px solid #DCC8BA !important;
    border-radius: 12px !important;
    color: #45232D !important;
}

/* ALL BUTTONS */

.stButton button,
.stDownloadButton button,
[data-testid="stDownloadButton"] button,
button[kind="primary"] {
    color: #F6F0E7 !important;
    -webkit-text-fill-color: #F6F0E7 !important;
    font-weight: 700 !important;
    border-radius: 12px !important;
    border: none !important;
    transition: 0.3s ease;
}

/* BUTTON TEXT */

.stButton button *,
.stDownloadButton button *,
[data-testid="stDownloadButton"] button *,
button[kind="primary"] * {
    color: #F6F0E7 !important;
    -webkit-text-fill-color: #F6F0E7 !important;
}

/* ANALYZE AND CLEAR BUTTONS */

.stButton button {
    background: #702D3B !important;
    padding: 12px 22px !important;
}

.stButton button:hover {
    background: #4A202D !important;
    color: #F6F0E7 !important;
    transform: translateY(-2px);
    box-shadow: 0 5px 15px rgba(74, 32, 45, 0.2);
}

/* DOWNLOAD BUTTON */

.stDownloadButton button,
[data-testid="stDownloadButton"] button {
    background: #8A4B59 !important;
    color: #F6F0E7 !important;
    -webkit-text-fill-color: #F6F0E7 !important;
    border-radius: 12px !important;
    padding: 12px 22px !important;
}

.stDownloadButton button:hover,
[data-testid="stDownloadButton"] button:hover {
    background: #4A202D !important;
}

/* BUTTON DISABLED STATE */

.stButton button:disabled,
.stDownloadButton button:disabled {
    color: #F6F0E7 !important;
    -webkit-text-fill-color: #F6F0E7 !important;
    opacity: 1 !important;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: #EADFD1;
}

/* SIDEBAR SPACING FIX */

[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-top: 1rem !important;
    padding-bottom: 40px !important;
}

[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.4rem !important;
}

[data-testid="stSidebar"] .stMarkdown p {
    line-height: 1.3 !important;
    margin-bottom: 0.2rem !important;
}

[data-testid="stSidebar"] hr {
    margin: 0.6rem 0 !important;
}

[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #542735 !important;
    margin-top: 0.35rem !important;
    margin-bottom: 0.35rem !important;
}

[data-testid="stSidebar"] .stCaption {
    line-height: 1.25 !important;
}

/* ALL FIVE SIDEBAR STEPS */

.sidebar-steps {
    display: flex;
    flex-direction: column;
    gap: 12px;
    color: #59434A;
    font-size: 15px;
    line-height: 1.4;
    padding: 5px 0 12px;
}

.sidebar-steps div {
    display: block;
    white-space: normal;
    overflow-wrap: anywhere;
}

/* METRIC CARDS */

[data-testid="stMetric"] {
    background: #FFFCF7;
    border: 1px solid #E7D9CA;
    border-radius: 15px;
    padding: 18px;
}

[data-testid="stMetricLabel"] {
    color: #80616A !important;
}

[data-testid="stMetricValue"] {
    color: #702D3B !important;
}

/* PROGRESS BAR */

.stProgress > div > div > div {
    background: #702D3B;
}

/* RESULT HEADINGS */

.result-heading {
    background: #EFE2D6;
    padding: 14px 18px;
    border-radius: 12px;
    color: #542735;
    font-weight: 700;
    margin-top: 20px;
    margin-bottom: 12px;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #927B75;
    font-size: 13px;
    padding: 25px 0 10px;
}

/* MOBILE SIDEBAR */

@media screen and (max-width: 768px) {
    .hero {
        padding: 28px 22px;
    }

    .hero h1 {
        font-size: 30px;
    }

    .sidebar-steps {
        gap: 10px;
    }
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

initialize_database()

if not require_login():
    st.stop()


# --------------------------------------------------
# FLOATING IT BACKGROUND
# --------------------------------------------------

st.markdown("""
<div class="floating-background">
    <div class="float-icon icon1">⌘</div>
    <div class="float-icon icon2">💻</div>
    <div class="float-icon icon3">{ }</div>
    <div class="float-icon icon4">⚙</div>
    <div class="float-icon icon5">✦</div>
    <div class="float-icon icon6">⌨</div>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# HERO SECTION
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>📄 ResumeIQ</h1>
    <p>
        Your intelligent career companion.
        Discover your resume strengths, identify skill gaps,
        and move closer to your dream job.
    </p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    current_user = st.session_state.get("authenticated_user", {})

    st.write(
        f"Welcome, {current_user.get('full_name', 'User')}!"
    )

    st.caption(current_user.get("email", ""))

    if st.button("Log out", use_container_width=True):
        logout()

    st.divider()

    st.markdown("## ✨ ResumeIQ")

    st.write("Your AI-powered career analysis platform.")

    st.divider()

    st.markdown("### How it works")

    st.markdown(
        """
        <div class="sidebar-steps">
            <div>📄 &nbsp;Upload your resume</div>
            <div>💼 &nbsp;Add your target job description</div>
            <div>🤖 &nbsp;Let Claude AI analyze your profile</div>
            <div>📊 &nbsp;Explore your personalized results</div>
            <div>📥 &nbsp;Download your PDF report</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    with st.expander("About the analysis"):
        st.caption(
            "The match score is an AI-generated estimate. "
            "It is not an actual ATS score or a guarantee of hiring success."
        )

        st.caption(
            "Your resume is sent to the configured AI service "
            "for analysis. Avoid uploading sensitive information."
        )


# --------------------------------------------------
# INPUT SECTION
# --------------------------------------------------

st.markdown("## Let's analyze your career profile")

st.markdown(
    "Provide your resume and the job description "
    "to receive a personalized analysis."
)

left, right = st.columns([1, 1], gap="large")


with left:

    st.markdown("""
    <div class="section-card">
        <div class="section-label">STEP 01</div>
        <h3>📄 Upload your resume</h3>
        <p>Upload your resume in PDF format.</p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    resume_file = st.file_uploader(
        "Choose your resume",
        type=["pdf"],
        help="Only PDF files are supported."
    )

    if resume_file:
        st.success(f"Resume uploaded: {resume_file.name}")


with right:

    st.markdown("""
    <div class="section-card">
        <div class="section-label">STEP 02</div>
        <h3>💼 Job description</h3>
        <p>Paste the job role and required qualifications.</p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    job_description = st.text_area(
        "Enter job description",
        height=190,
        placeholder=(
            "Paste the job responsibilities, "
            "technical skills, qualifications and requirements here..."
        )
    )


# --------------------------------------------------
# ANALYZE BUTTON
# --------------------------------------------------

st.write("")

analyze_clicked = st.button(
    "✨ Analyze My Resume",
    type="primary",
    use_container_width=True
)


if analyze_clicked:

    if not resume_file:

        st.error("Please upload your resume in PDF format.")

    elif not job_description.strip():

        st.error("Please enter the job description.")

    else:

        try:

            with st.spinner("📄 Reading your resume..."):

                resume_text = extract_resume_text(
                    resume_file.getvalue()
                )

            if len(resume_text.strip()) < 40:

                st.error(
                    "Not enough text could be extracted. "
                    "Please upload a text-based PDF."
                )

            else:

                with st.spinner(
                    "🤖 Claude AI is analyzing your career profile..."
                ):

                    result = analyze_resume(
                        resume_text,
                        job_description
                    )

                st.session_state["analysis_result"] = result

                st.session_state["resume_name"] = resume_file.name

                st.session_state["job_description"] = job_description

                st.success("Your resume analysis is complete!")

        except Exception as exc:

            st.error(f"Analysis failed: {exc}")

            st.info(
                "Check your ANTHROPIC_API_KEY in the .env file "
                "and confirm that your API account has access."
            )


# --------------------------------------------------
# ANALYSIS RESULTS
# --------------------------------------------------

result = st.session_state.get("analysis_result")


if result:

    st.divider()

    st.markdown("## 📊 Your Resume Analysis Dashboard")

    st.write(
        "Here is how your resume compares with your target job."
    )

    score = float(result["match_score"])

    safe_score = max(0, min(100, score))

    matching_count = len(result["matching_skills"])

    missing_count = len(result["missing_skills"])


    # METRIC CARDS

    a, b, c = st.columns(3)

    a.metric(
        "🎯 Estimated Match",
        f"{score:g}/100"
    )

    b.metric(
        "✅ Matching Skills",
        matching_count
    )

    c.metric(
        "📌 Skills to Develop",
        missing_count
    )

    st.write("")

    st.markdown("### Overall compatibility")

    st.progress(safe_score / 100)

    st.caption(
        "This score is an AI-generated estimate, "
        "not a real ATS score."
    )


    # RESUME SUMMARY

    st.markdown(
        '<div class="result-heading">📝 Resume Overview</div>',
        unsafe_allow_html=True
    )

    st.write(result["resume_summary"])


    # SKILLS COMPARISON

    st.markdown(
        '<div class="result-heading">💡 Skills Comparison</div>',
        unsafe_allow_html=True
    )

    x, y = st.columns(2)

    with x:

        st.markdown("### ✅ Matching Skills")

        if result["matching_skills"]:

            for item in result["matching_skills"]:

                st.success(f"✓ {item}")

        else:

            st.info("No clear matching skills identified.")


    with y:

        st.markdown("### 🎯 Skills to Develop")

        if result["missing_skills"]:

            for item in result["missing_skills"]:

                st.warning(f"• {item}")

        else:

            st.success("No major skill gaps identified.")


    # EXPERIENCE ANALYSIS

    st.markdown(
        '<div class="result-heading">💼 Experience Analysis</div>',
        unsafe_allow_html=True
    )

    st.write(result["experience_analysis"])


    # EDUCATION ANALYSIS

    st.markdown(
        '<div class="result-heading">🎓 Education Analysis</div>',
        unsafe_allow_html=True
    )

    st.write(result["education_analysis"])


    # ATS KEYWORDS

    st.markdown(
        '<div class="result-heading">🔍 ATS Keywords</div>',
        unsafe_allow_html=True
    )

    if result["ats_keywords"]:

        for keyword in result["ats_keywords"]:

            st.markdown(f"- {keyword}")

    else:

        st.info("No additional keywords suggested.")


    # RECOMMENDED IMPROVEMENTS

    st.markdown(
        '<div class="result-heading">🚀 Recommended Improvements</div>',
        unsafe_allow_html=True
    )

    for item in result["improvement_suggestions"]:

        st.markdown(f"- {item}")


    # INTERVIEW QUESTIONS

    st.markdown(
        '<div class="result-heading">🎤 Personalized Interview Practice</div>',
        unsafe_allow_html=True
    )

    for i, item in enumerate(
        result["interview_questions"], 1
    ):

        with st.expander(f"Interview Question {i}"):

            st.write(item)


    # PDF REPORT

    st.divider()

    st.markdown("## 📥 Download Your Report")

    pdf = create_pdf_report(
        result,
        st.session_state.get("resume_name", "Resume")
    )

    st.download_button(
        "⬇️ Download Analysis Report (PDF)",
        data=pdf,
        file_name="resume_analysis_report.pdf",
        mime="application/pdf",
        use_container_width=True
    )


    # CLEAR RESULTS

    if st.button(
        "🔄 Clear Results / Analyze Another Resume",
        use_container_width=True
    ):

        st.session_state.pop("analysis_result", None)

        st.session_state.pop("resume_name", None)

        st.session_state.pop("job_description", None)

        st.rerun()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown("""
<div class="footer">
    <b>Your Career. Analyzed. Your Next Move. Defined.</b>
    <br>
    ResumeIQ · Intelligent Resume Analysis
</div>
""", unsafe_allow_html=True)
