
import json
import os
from groq import Groq
from modules.analysis_schema import ResumeAnalysis
from modules.prompt_templates import SYSTEM_PROMPT, build_analysis_prompt

def analyze_resume(resume_text: str, job_description: str) -> dict:
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to your .env file.")

    client = Groq(api_key=api_key)

    message = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_analysis_prompt(resume_text, job_description),
            },
        ],
        temperature=0.2,
        max_tokens=3000,
        response_format={"type": "json_object"},
    )

    raw = message.choices[0].message.content.strip()
    data = json.loads(raw)

    return ResumeAnalysis.model_validate(data).model_dump()