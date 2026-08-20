import json
import os

from openai import OpenAI
from dotenv import load_dotenv


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    raise ValueError(
        "OPENAI_API_KEY is missing from the .env file."
    )


client = OpenAI(api_key=api_key)


SYSTEM_PROMPT = """
You are an expert US technical recruiter and resume analyst.

Your job is to compare a candidate's resume against a job description.

Analyze ONLY information supported by the resume.

Never invent:
- Skills
- Years of experience
- Education
- Certifications
- Job titles
- Industry experience
- Work authorization
- Location
- Technologies

If information is not found, say "Not found."

Evaluate:

1. Overall candidate fit
2. Relevant skills
3. Missing skills
4. Relevant experience
5. Industry experience
6. Education
7. Certifications
8. Strengths
9. Concerns
10. Interview questions

Be conservative when information is unclear.

A missing skill is not automatically a red flag.

Distinguish between:
- Clearly demonstrated
- Partially demonstrated
- Not found
"""


def analyze_resume(resume_text: str, job_description: str):

    user_prompt = f"""
Analyze this candidate against the job description.

========================
JOB DESCRIPTION
========================

{job_description}


========================
CANDIDATE RESUME
========================

{resume_text}


Return your analysis as JSON using exactly this structure:

{{
    "score": 0,
    "recommendation": "Strong Fit",
    "summary": "",

    "matchedSkills": [],

    "missingSkills": [],

    "strengths": [],

    "concerns": [],

    "questions": []
}}

Score the candidate from 0 to 100.

Recommendation must be one of:

"Strong Fit"
"Possible Fit"
"Not a Fit"

Keep the summary concise.

Return ONLY valid JSON.
"""

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=0.1
    )

    content = response.choices[0].message.content

    try:
        return json.loads(content)

    except json.JSONDecodeError:

        # Handle occasional markdown JSON
        content = content.replace("```json", "")
        content = content.replace("```", "")
        content = content.strip()

        return json.loads(content)