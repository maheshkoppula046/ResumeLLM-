"""
LLM-based CV Matcher
Uses Groq API (free & fast) to score and rank resumes against a job description.

Get a free API key at: https://console.groq.com
"""

import json
from groq import Groq

client = Groq()
MODEL = "llama-3.3-70b-versatile"

PARSE_JD_PROMPT = """\
You are an expert HR analyst. Analyze the following job description and extract structured requirements.

JOB DESCRIPTION:
{job_description}

Return ONLY a valid JSON object (no markdown, no explanation, no code fences) with this exact structure:
{{
  "job_title": "string",
  "required_skills": ["skill1", "skill2"],
  "preferred_skills": ["skill1"],
  "required_experience_years": 0,
  "education_requirement": "string or null",
  "key_responsibilities": ["responsibility1"],
  "keywords": ["keyword1"]
}}
"""

SCORE_RESUME_PROMPT = """\
You are an expert technical recruiter. Score the following resume against the job requirements.

JOB REQUIREMENTS:
{job_requirements}

CANDIDATE RESUME:
{resume_text}

Return ONLY a valid JSON object (no markdown, no explanation, no code fences):
{{
  "candidate_name": "string (extract from resume, or Unknown)",
  "overall_score": 75,
  "skills_match_score": 80,
  "experience_score": 70,
  "education_score": 75,
  "matched_skills": ["skill1", "skill2"],
  "missing_skills": ["skill1"],
  "years_of_experience": 5,
  "strengths": ["strength1", "strength2", "strength3"],
  "weaknesses": ["weakness1", "weakness2"],
  "summary": "2-3 sentence hiring recommendation"
}}

Scoring: overall = skills 40% + experience 35% + education 25%.
All scores must be plain integers 0-100.
"""


def _clean_json(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        lines = [l for l in raw.split("\n") if not l.strip().startswith("```")]
        raw = "\n".join(lines).strip()
    return raw


def _call(prompt: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "You are a precise JSON-outputting assistant. Always respond with valid JSON only, no explanations, no markdown."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.1,
        max_tokens=1024,
    )
    return response.choices[0].message.content


def parse_job_description(job_text: str) -> dict:
    raw = _call(PARSE_JD_PROMPT.format(job_description=job_text))
    return json.loads(_clean_json(raw))


def score_resume(resume_text: str, job_requirements: dict) -> dict:
    prompt = SCORE_RESUME_PROMPT.format(
        job_requirements=json.dumps(job_requirements, indent=2),
        resume_text=resume_text[:4000]
    )
    raw = _call(prompt)
    return json.loads(_clean_json(raw))


def rank_candidates(resumes: dict, job_requirements: dict, progress_callback=None) -> list:
    results = []
    for i, (filename, text) in enumerate(resumes.items(), 1):
        if progress_callback:
            progress_callback(i, len(resumes), filename)
        try:
            scores = score_resume(text, job_requirements)
            scores["filename"] = filename
            scores["rank"] = 0
            results.append(scores)
        except Exception as e:
            results.append({"filename": filename, "candidate_name": "Parse Error", "overall_score": 0, "error": str(e), "rank": 0})

    results.sort(key=lambda x: x.get("overall_score", 0), reverse=True)
    for i, r in enumerate(results, 1):
        r["rank"] = i
    return results