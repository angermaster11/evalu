from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from middlewares.auth_required import auth_required
from utils.pdf_reader import extract_pdf_text
from datetime import datetime
from bson import ObjectId
import cloudinary.uploader
import whisper
import tempfile
from config.db import db
from langchain_openai import ChatOpenAI
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter(tags=["interview"])

OPEN_AI_KEY = os.getenv("OPEN_AI_KEY")

llm = ChatOpenAI(
    model_name="gpt-4o-mini",
    temperature=0.3,
    openai_api_key=OPEN_AI_KEY
)

# Whisper model
model = whisper.load_model("medium")

# Collections
submissions_collection = db["submissions"]
viva_sessions_collection = db["viva_sessions"]


# ---------------------------------------------------------------------
# 1️⃣ Generate Interview Questions from PDF
# ---------------------------------------------------------------------
async def generate_interview_questions_from_pdf(pdf_text: str):
    prompt = f"""
You are an expert technical interviewer.
Based on the following project description, generate EXACTLY 5 interview questions.

First question MUST be:
1. Give your introduction.

Project Description:
{pdf_text}

Return ONLY a numbered list:
1. ...
2. ...
3. ...
4. ...
5. ...
"""

    response = await llm.apredict(prompt)

    questions = []
    for line in response.split("\n"):
        line = line.strip()
        if line[:2].isdigit() or line.startswith(("1.", "2.", "3.", "4.", "5.")):
            q = line.split(".", 1)[1].strip()
            questions.append(q)

    if len(questions) != 5:
        raise HTTPException(500, "Failed to generate complete interview questions.")

    return questions


# ---------------------------------------------------------------------
# 2️⃣ Evaluate candidate answer using GPT
# ---------------------------------------------------------------------
async def evaluate_answer_with_llm(question: str, answer: str, pdf_text: str):
    prompt = f"""
Evaluate the candidate's answer based on clarity, technical correctness, relevance and depth.

PDF Summary:
{pdf_text}

Question:
{question}

Answer:
{answer}

Respond EXACTLY in this format:

Score: <0-10>
Feedback: <short constructive feedback>
"""

    response = await llm.apredict(prompt)

    score = 0
    feedback = ""

    for line in response.split("\n"):
        line = line.strip()
        if line.startswith("Score:"):
            try:
                score = int(line.split(":")[1].strip())
            except:
                score = 0
        elif line.startswith("Feedback:"):
            feedback = line.split(":", 1)[1].strip()

    return {"score": score, "feedback": feedback}


# ---------------------------------------------------------------------
# 3️⃣ Create Final Viva Summary (MARKDOWN)
# ---------------------------------------------------------------------
async def generate_viva_summary(pdf_text: str, questions: list, answers: list, scores: list):
    qa_block = ""
    for q, a, s in zip(questions, answers, scores):
        qa_block += f"### Question\n{q}\n\n### Answer\n{a}\n\n### Score: {s}/10\n\n---\n\n"

    prompt = f"""
You are an expert senior technical interviewer.

Generate a **professional MARKDOWN summary** for the candidate's viva performance.

Include these sections:

## 📝 Overall Performance Summary
(2–3 lines)

## ✅ Strengths
- Bullet points

## ⚠️ Weaknesses
- Bullet points

## 🧠 Technical Depth Evaluation
(2–4 lines)

## 🏁 Final Recommendation
(Short conclusion)

Below is the interview transcript with scores:

{qa_block}

PDF Project Summary:
{pdf_text}

Write ONLY markdown. No extra explanation.
"""

    summary = await llm.apredict(prompt)
    return summary.strip()


# ---------------------------------------------------------------------
# 4️⃣ PDF Upload + Viva Session Creation
# ---------------------------------------------------------------------
@router.post("/interview-data")
async def get_interview_data(
    file: UploadFile = File(...),
    user: dict = Depends(auth_required)
):

    if file.content_type != "application/pdf":
        raise HTTPException(400, "Only PDF allowed.")

    # Upload PDF
    upload = cloudinary.uploader.upload(file.file, resource_type="raw")
    pdf_url = upload.get("secure_url")

    # Extract text
    pdf_text = await extract_pdf_text(pdf_url)
    if not pdf_text:
        raise HTTPException(500, "Failed to extract PDF text.")

    # Save submission
    await submissions_collection.insert_one({
        "userId": str(user["id"]),
        "pdfUrl": pdf_url,
        "pdfText": pdf_text,
        "roundId": "viva",
        "submittedAt": datetime.utcnow(),
    })

    # Generate questions
    questions = await generate_interview_questions_from_pdf(pdf_text)

    session_doc = {
        "userId": str(user["id"]),
        "pdfUrl": pdf_url,
        "pdfText": pdf_text,
        "questions": questions,
        "answers": [],
        "scores": [],
        "feedbacks": [],
        "currentIndex": 0,
        "totalScore": 0,
        "maxQuestions": 5,
        "isFinished": False,
        "createdAt": datetime.utcnow()
    }

    result = await viva_sessions_collection.insert_one(session_doc)
    session_id = str(result.inserted_id)

    return {
        "success": True,
        "sessionId": session_id,
        "question": questions[0],
        "questionIndex": 0,
        "totalQuestions": 5
    }


# ---------------------------------------------------------------------
# 5️⃣ Handle Audio → Whisper → LLM Evaluation →
#     Save Viva Summary & Score to submissions
# ---------------------------------------------------------------------
@router.post("/answer-audio")
async def answer_audio(
    sessionId: str = Form(...),
    eventId: str = Form(None),
    questionIndex: int = Form(...),
    file: UploadFile = File(...),
    user: dict = Depends(auth_required)
):
    print("eventId",eventId)
    # Fetch session
    session = await viva_sessions_collection.find_one({"_id": ObjectId(sessionId)})
    if not session:
        raise HTTPException(404, "Session not found.")

    if str(session["userId"]) != str(user["id"]):
        raise HTTPException(403, "Unauthorized session access.")

    if session["isFinished"]:
        raise HTTPException(400, "Interview already completed.")

    if questionIndex != session["currentIndex"]:
        raise HTTPException(400, "Invalid question index.")

    # Save audio temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    # Whisper transcription
    whisper_result = model.transcribe(tmp_path, fp16=True)
    transcript = whisper_result.get("text", "").strip()

    if not transcript:
        raise HTTPException(500, "Transcription failed.")

    # Evaluate
    question = session["questions"][questionIndex]
    eval_result = await evaluate_answer_with_llm(question, transcript, session["pdfText"])
    score = eval_result["score"]
    feedback = eval_result["feedback"]

    # Update session data
    answers = session["answers"] + [transcript]
    scores = session["scores"] + [score]
    feedbacks = session["feedbacks"] + [feedback]
    next_index = questionIndex + 1
    finished = next_index >= session["maxQuestions"]
    total_score = sum(scores)

    await viva_sessions_collection.update_one(
        {"_id": ObjectId(sessionId)},
        {"$set": {
            "answers": answers,
            "scores": scores,
            "feedbacks": feedbacks,
            "currentIndex": next_index,
            "isFinished": finished,
            "totalScore": total_score
        }}
    )

    # FINAL: Save viva score & summary inside submissions_collection
    if finished:

        viva_summary = await generate_viva_summary(
            session["pdfText"],
            session["questions"],
            answers,
            scores
        )
        team = db["teams"]
        team_data = await team.find_one({"eventId": eventId,"members.userId": str(user["id"])})
        print("team_data",team_data)
        team_name = team_data.get("teamName","N/A") if team_data else "N/A"
        print(team_name)

        await submissions_collection.update_one(
            {"userId": str(user["id"]), "roundId": "viva", "eventId": eventId,"teamName":team_name,"teamId":str(team_data["_id"]) if team_data else None },
            {"$set": {
                "aiResult.vivaScore": total_score,
                "aiResult.vivaSummary": viva_summary,
                "aiResult.vivaAnswers": answers,
                "aiResult.vivaScores": scores,
                "aiResult.vivaFeedbacks": feedbacks,
                "completedAt": datetime.utcnow()
            }},
            upsert=True
        )
        print("Saved viva summary to submissions.")

    return {
        "success": True,
        "transcript": transcript,
        "score": score,
        "feedback": feedback,
        "nextQuestion": None if finished else session["questions"][next_index],
        "nextIndex": next_index,
        "done": finished,
        "totalScore": total_score,
        "answeredCount": len(answers),
        "totalQuestions": session["maxQuestions"]
    }
