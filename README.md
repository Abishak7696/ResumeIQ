# AI Resume Analyzer (Claude AI)

A beginner-friendly Streamlit application that compares a PDF resume with a job description using the Anthropic Claude API. It provides an estimated fit score, skill comparison, improvement ideas, ATS keyword suggestions and interview practice questions.

> **Important:** The score is an AI-generated estimate, not a real ATS score, hiring probability, or guarantee of selection. Review every suggestion and only add skills/keywords that are genuinely true.

## Features
- Upload and extract text from a PDF resume
- Paste a job description
- Analyze resume/JD alignment with Claude
- Validate Claude's JSON response with Pydantic
- Display matching skills, gaps, experience/education notes and improvement suggestions
- Generate five role-specific interview questions
- Download a PDF report

## Requirements
- Python 3.10+
- An Anthropic API key with API access and billing configured

## Run locally (Windows)

1. Extract the ZIP and open the project folder in VS Code.
2. Open a terminal in that folder.
3. Create and activate a virtual environment:

```bash
py -m venv .venv
.venv\\Scripts\\activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Copy `.env.example` and rename the copy to `.env`. Put your API key after `ANTHROPIC_API_KEY=`. Never share or upload this file.

6. Start the app:

```bash
streamlit run app.py
```

The app opens in your browser, usually at `http://localhost:8501`.

## Run tests

```bash
pytest
```

## Project structure

```text
ai_resume_analyzer/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── modules/
│   ├── __init__.py
│   ├── analysis_schema.py
│   ├── claude_service.py
│   ├── prompt_templates.py
│   ├── report_generator.py
│   └── resume_parser.py
└── tests/
    └── test_analysis.py
```

## Skills demonstrated
- Python modules, functions and exception handling
- Third-party API integration using the Anthropic SDK
- Prompt engineering with role, constraints and structured output
- JSON parsing and Pydantic validation
- PDF text extraction and report generation
- Streamlit UI and basic testing

## Current limitations
- Text-based PDFs only; scanned/image-only PDFs need OCR.
- No user accounts or persistent analysis history.
- Resume content is sent to Anthropic for analysis. Do not upload sensitive documents unless you are comfortable with that processing.
- Check the current Anthropic model names and availability in your account if the default model is unavailable.
