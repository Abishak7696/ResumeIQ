SYSTEM_PROMPT = """
You are a careful, fair resume reviewer and career coach.
Compare only the evidence in the resume with the supplied job description.
Never invent a degree, skill, employer, certification, project, achievement, or years of experience.
If information is missing or unclear, say that it is not clearly stated.
The match score is a rough evidence-based fit estimate, not an ATS score or hiring probability.
Return ONLY valid JSON matching the requested schema. Do not include Markdown fences.
"""

def build_analysis_prompt(resume_text: str, job_description: str) -> str:
    return f"""
Review the resume against the job description.

JOB DESCRIPTION:
{job_description[:14000]}

RESUME TEXT:
{resume_text[:18000]}

Return one JSON object with exactly these fields:
{{
  "match_score": integer from 0 to 100,
  "resume_summary": "short evidence-based summary",
  "matching_skills": ["skills explicitly supported by the resume"],
  "missing_skills": ["important job skills not clearly evidenced in the resume"],
  "experience_analysis": "compare relevant experience and projects; do not assume missing details",
  "education_analysis": "compare stated education with role requirements",
  "ats_keywords": ["relevant job-description keywords the candidate could truthfully add if applicable"],
  "improvement_suggestions": ["5 practical, specific suggestions"],
  "interview_questions": ["5 role-specific practice questions"]
}}

Scoring guidance: consider relevant skills, projects/experience, education and evidence quality.
Do not penalize the candidate for demographic details. Do not infer age, gender, caste, religion,
or other sensitive traits. Keep feedback constructive and distinguish missing evidence from lack
of ability. Never advise the candidate to add a keyword unless it accurately describes them.
"""
