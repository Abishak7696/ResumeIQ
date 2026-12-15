from pydantic import BaseModel, Field, field_validator
from typing import List

class ResumeAnalysis(BaseModel):
    match_score: int = Field(ge=0, le=100)
    resume_summary: str
    matching_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    experience_analysis: str
    education_analysis: str
    ats_keywords: List[str] = Field(default_factory=list)
    improvement_suggestions: List[str] = Field(default_factory=list)
    interview_questions: List[str] = Field(default_factory=list)

    @field_validator("interview_questions")
    @classmethod
    def limit_questions(cls, value):
        return value[:5]
