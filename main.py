import os
import json
import time
import traceback

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from google import genai
from google.genai import types

import pymupdf


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("=" * 60)
    print("WARNING: GEMINI_API_KEY IS NOT SET")
    print("=" * 60)


# ============================================================
# GEMINI CLIENT
# ============================================================

client = None

if GEMINI_API_KEY:

    try:

        client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        print("Gemini client initialized successfully.")

    except Exception as e:

        print("=" * 60)
        print("ERROR INITIALIZING GEMINI")
        print("=" * 60)

        print(e)

else:

    print("Gemini client was not initialized.")


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="AI Resume Analyzer",
    description="Analyze resumes against job descriptions using Gemini AI",
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,

    allow_origins=["*"],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"],
)


# ============================================================
# HOME
# ============================================================

@app.get("/")
def home():

    return {
        "message": "AI Resume Analyzer API is running",
        "docs": "/docs"
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return {
        "status": "healthy",

        "gemini_configured": bool(
            GEMINI_API_KEY
        ),

        "gemini_client": client is not None
    }


# ============================================================
# PDF TEXT EXTRACTION
# ============================================================

def extract_text_from_pdf(
    pdf_bytes: bytes
) -> str:

    try:

        if not pdf_bytes:

            raise ValueError(
                "The PDF file is empty."
            )

        document = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        text_parts = []

        for page in document:

            page_text = page.get_text(
                "text"
            )

            if page_text:

                text_parts.append(
                    page_text
                )

        document.close()

        text = "\n\n".join(
            text_parts
        )

        text = text.strip()

        if not text:

            raise ValueError(
                "No text could be extracted from "
                "the PDF. The PDF may be scanned "
                "or image-based."
            )

        return text

    except ValueError:

        raise

    except Exception as e:

        print("=" * 60)
        print("PDF EXTRACTION ERROR")
        print("=" * 60)

        traceback.print_exc()

        raise Exception(
            f"Could not extract text from PDF: {str(e)}"
        )


# ============================================================
# RESUME ANALYSIS PROMPT
# ============================================================

def build_analysis_prompt(
    resume_text: str,
    job_description: str
) -> str:

    return f"""
You are an expert technical recruiter and professional
resume evaluator.

Compare the candidate's resume against the job description.

Be objective and conservative.

Do NOT invent information.

Do NOT assume that the candidate has a skill unless it is
clearly supported by the resume.

Distinguish between required and preferred qualifications.

============================================================
JOB DESCRIPTION
============================================================

{job_description}


============================================================
RESUME
============================================================

{resume_text}


============================================================
ANALYZE THE FOLLOWING
============================================================

1. Overall candidate fit
2. Required qualifications
3. Preferred qualifications
4. Years of experience
5. Job title alignment
6. Technical skills
7. Industry experience
8. Manufacturing experience
9. Quality engineering experience
10. Certifications
11. Education
12. Leadership experience
13. Location requirements
14. Strengths
15. Missing qualifications
16. Concerns
17. Relevant experience


============================================================
SCORING
============================================================

Give an overall score from 0 to 100.

90-100 = Exceptional fit
80-89  = Strong fit
70-79  = Good fit
60-69  = Moderate fit
50-59  = Weak fit
0-49   = Poor fit


============================================================
RETURN ONLY THIS JSON STRUCTURE
============================================================

{{
    "overall_score": 0,

    "recommendation": "Strong Fit",

    "summary": "Short overall assessment.",

    "matching_skills": [
        "skill 1",
        "skill 2"
    ],

    "missing_skills": [
        "skill 1",
        "skill 2"
    ],

    "experience_match": "Strong",

    "education_match": "Strong",

    "industry_match": "Strong",

    "key_strengths": [
        "strength 1",
        "strength 2"
    ],

    "concerns": [
        "concern 1",
        "concern 2"
    ],

    "relevant_experience": [
        "relevant experience 1",
        "relevant experience 2"
    ],

    "final_reason": "Explain why this candidate should or should not move forward."
}}


============================================================
IMPORTANT
============================================================

- overall_score must be between 0 and 100.
- Do not invent experience.
- Do not invent certifications.
- Do not invent education.
- Do not invent employers.
- Do not invent years of experience.
- Do not assume skills that are not present.
- Clearly identify missing information.
- Focus heavily on required qualifications.
- Return ONLY valid JSON.
"""


# ============================================================
# GEMINI ANALYSIS
# ============================================================

def analyze_resume_with_ai(
    resume_text: str,
    job_description: str
):

    if not GEMINI_API_KEY:

        raise Exception(
            "GEMINI_API_KEY is missing. "
            "Check your .env file."
        )

    if client is None:

        raise Exception(
            "Gemini client is not initialized."
        )

    prompt = build_analysis_prompt(
        resume_text,
        job_description
    )


    # ========================================================
    # MODELS TO TRY
    # ========================================================

    models_to_try = [

        "gemini-3.7-flash",

        "gemini-3.6-flash",

        "gemini-2.5-flash"

    ]


    last_error = None


    # ========================================================
    # TRY EACH MODEL
    # ========================================================

    for model_name in models_to_try:

        print("=" * 60)

        print(
            f"Trying Gemini model: {model_name}"
        )

        print("=" * 60)


        # ----------------------------------------------------
        # RETRY EACH MODEL 3 TIMES
        # ----------------------------------------------------

        for attempt in range(1, 4):

            try:

                print(
                    f"Attempt {attempt}/3"
                )


                response = client.models.generate_content(

                    model=model_name,

                    contents=prompt,

                    config=types.GenerateContentConfig(

                        response_mime_type="application/json",

                        temperature=0.2
                    )
                )


                # ------------------------------------------------
                # CHECK RESPONSE
                # ------------------------------------------------

                if not response:

                    raise Exception(
                        "Gemini returned no response."
                    )


                result = response.text


                if not result:

                    raise Exception(
                        "Gemini returned an empty response."
                    )


                result = result.strip()


                # ------------------------------------------------
                # REMOVE MARKDOWN JSON FENCES
                # ------------------------------------------------

                if result.startswith(
                    "```json"
                ):

                    result = result[7:]


                elif result.startswith(
                    "```"
                ):

                    result = result[3:]


                if result.endswith(
                    "```"
                ):

                    result = result[:-3]


                result = result.strip()


                # ------------------------------------------------
                # PARSE JSON
                # ------------------------------------------------

                try:

                    analysis = json.loads(
                        result
                    )

                except json.JSONDecodeError:

                    print(
                        "Gemini returned invalid JSON:"
                    )

                    print(result)

                    raise Exception(
                        "Gemini returned invalid JSON."
                    )


                # ------------------------------------------------
                # VALIDATE RESULT
                # ------------------------------------------------

                required_fields = [

                    "overall_score",

                    "recommendation",

                    "summary",

                    "matching_skills",

                    "missing_skills",

                    "experience_match",

                    "education_match",

                    "industry_match",

                    "key_strengths",

                    "concerns",

                    "relevant_experience",

                    "final_reason"

                ]


                for field in required_fields:

                    if field not in analysis:

                        raise Exception(
                            f"Gemini response is missing "
                            f"field: {field}"
                        )


                # ------------------------------------------------
                # VALIDATE SCORE
                # ------------------------------------------------

                try:

                    score = float(
                        analysis["overall_score"]
                    )

                except Exception:

                    raise Exception(
                        "overall_score must be a number."
                    )


                score = max(
                    0,
                    min(
                        100,
                        score
                    )
                )


                analysis[
                    "overall_score"
                ] = score


                # ------------------------------------------------
                # SUCCESS
                # ------------------------------------------------

                print("=" * 60)

                print(
                    f"SUCCESS using {model_name}"
                )

                print("=" * 60)


                return analysis


            except Exception as e:

                last_error = e


                print("=" * 60)

                print(
                    f"ERROR with {model_name}"
                )

                print(e)

                print("=" * 60)


                # ------------------------------------------------
                # WAIT BEFORE RETRY
                # ------------------------------------------------

                if attempt < 3:

                    wait_time = attempt * 3

                    print(
                        f"Waiting {wait_time} seconds..."
                    )

                    time.sleep(
                        wait_time
                    )


        # ========================================================
        # MODEL FAILED
        # ========================================================

        print(
            f"Model {model_name} failed."
        )

        print(
            "Trying next model..."
        )


    # ============================================================
    # ALL MODELS FAILED
    # ============================================================

    raise Exception(
        "All Gemini models failed. "
        f"Last error: {last_error}"
    )


# ============================================================
# ANALYZE ENDPOINT
# ============================================================

@app.post("/analyze")
async def analyze_resume(

    resume: UploadFile = File(...),

    job_description: str = Form(...)
):

    try:

        # ====================================================
        # VALIDATE RESUME
        # ====================================================

        if not resume.filename:

            raise HTTPException(

                status_code=400,

                detail=(
                    "No resume file was provided."
                )
            )


        if not resume.filename.lower().endswith(
            ".pdf"
        ):

            raise HTTPException(

                status_code=400,

                detail=(
                    "Only PDF resumes are supported."
                )
            )


        # ====================================================
        # VALIDATE JOB DESCRIPTION
        # ====================================================

        if not job_description.strip():

            raise HTTPException(

                status_code=400,

                detail=(
                    "Job description cannot be empty."
                )
            )


        # ====================================================
        # READ PDF
        # ====================================================

        pdf_bytes = await resume.read()


        if not pdf_bytes:

            raise HTTPException(

                status_code=400,

                detail=(
                    "The uploaded PDF is empty."
                )
            )


        # ====================================================
        # EXTRACT TEXT
        # ====================================================

        resume_text = extract_text_from_pdf(
            pdf_bytes
        )


        if not resume_text:

            raise HTTPException(

                status_code=400,

                detail=(
                    "Could not extract text from "
                    "the PDF. The resume may be "
                    "scanned or image-based."
                )
            )


        # ====================================================
        # LIMIT INPUT SIZE
        # ====================================================

        resume_text = resume_text[:30000]

        job_description = (
            job_description[:15000]
        )


        # ====================================================
        # ANALYZE
        # ====================================================

        analysis = analyze_resume_with_ai(

            resume_text=resume_text,

            job_description=job_description
        )


        # ====================================================
        # RETURN RESULT
        # ====================================================

        return {

            "success": True,

            "filename": resume.filename,

            "analysis": analysis
        }


    except HTTPException:

        raise


    except Exception as e:

        print("=" * 60)

        print(
            "ERROR WHILE ANALYZING RESUME"
        )

        print("=" * 60)

        traceback.print_exc()


        raise HTTPException(

            status_code=500,

            detail=str(e)
        )


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    import uvicorn


    uvicorn.run(

        "main:app",

        host="127.0.0.1",

        port=8000,

        reload=True
    )