# ResumeIQ – AI Resume Analyzer (Groq AI)

ResumeIQ is an AI-powered resume analyzer built using Python and Streamlit. It compares a PDF resume with a job description using the Groq API and provides useful feedback to help users improve their resumes.

> **Important:** The fit score is an AI-generated estimate. It is not an official ATS score or a guarantee of selection. Always review suggestions and include only skills and experience that are genuinely yours.

## FEATURES

- User registration and login system
- SQLite database for user account storage
- Upload and extract text from PDF resumes
- Paste a job description for comparison
- AI-powered resume analysis using Groq API
- Resume fit score estimation
- Matching skills and missing skills identification
- Resume improvement suggestions
- ATS keyword recommendations
- Role-specific interview practice questions
- Downloadable PDF analysis report
- Custom beige and maroon user interface

## TECHNOLOGIES USED

- Python
- Streamlit
- Groq API
- SQLite
- Pydantic
- PyPDF
- ReportLab
- Python-dotenv

## REQUIREMENTS

- Python 3.10+
- A Groq API key

## RUN LOCALLY (WINDOWS)

1. Open the project folder in VS Code.
2. Open the terminal inside the project folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Create a `.env` file in the main project folder and add your Groq API key:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

6. Start the application:

   ```powershell
   streamlit run app.py
   ```

The application will usually open at `http://localhost:8501`.

**Important:** Never upload your `.env` file or API key to GitHub.

## PROJECT STRUCTURE

```text
ResumeIQ/
├── app.py
├── requirements.txt
├── .gitignore
├── README.md
└── modules/
    ├── __init__.py
    ├── analysis_schema.py
    ├── auth.py
    ├── claude_service.py
    ├── database.py
    ├── prompt_templates.py
    ├── report_generator.py
    └── resume_parser.py
```

## SKILLS DEMONSTRATED

- Python programming and modular development
- AI API integration using Groq
- Prompt engineering
- JSON parsing and Pydantic validation
- PDF text extraction and report generation
- SQLite database management
- User authentication
- Streamlit application development
- Exception handling and testing

## CURRENT LIMITATIONS

- Text-based PDFs are supported; scanned PDFs may require OCR.
- The analysis depends on the quality of the uploaded resume and job description.
- SQLite storage on cloud hosting may not provide permanent data persistence.
- Resume content is sent to the Groq API for analysis. Avoid uploading sensitive documents unless you are comfortable with that processing.
- Password reset by email requires the appropriate email/SMTP configuration.
