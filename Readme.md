# EvalX — AI-Powered Evaluation Platform

EvalX is an AI-driven evaluation system designed to automate common assessment workflows used in project fairs, hackathons, and academic evaluations. It combines automated PPT evaluation, codebase analysis, and a virtual viva/interview mode — all tied together with a real-time leaderboard so judges can compare team performance instantly.

---

## Core Features

- **AI-Powered PPT Evaluator**
   - Upload a project report or PPT/PDF.
   - AI extracts structure, key points, and context.
   - Scores clarity, organization, problem statement, solution design, innovation, feasibility, and presentation quality.
   - Produces a summary and actionable improvement suggestions.

- **GitHub Repository Evaluator**
   - AI clones and inspects repositories for:
      - Code quality, modularity, and architecture
      - Documentation completeness and README quality
      - Commit history and contribution patterns
      - Security flags and dependency issues
   - Returns an overall score and a per-area breakdown to help judges evaluate project depth quickly.

- **Virtual Viva / Interview Mode**
   - Full-screen interview UI (exam-style).
   - AI conducts structured interviews: introduction, project questions, technical and logic rounds.
   - Records responses (audio/video), transcribes them, and evaluates answers using LLMs.
   - Produces scoring, weaknesses, and feedback for each participant.

- **Real-Time Leaderboard**
   - Aggregates scores from PPT, repo, and viva evaluators.
   - Supports per-round and overall rankings.
   - Updates in real-time so judges see top performers instantly.

---

## Tech Stack

- Frontend: React, Tailwind CSS, Framer Motion, Axios
- Backend: FastAPI, Python
- AI: OpenAI / custom LLM pipelines, Whisper (audio), local AI pipelines
- Storage & Media: Cloudinary
- Repo tooling: GitPython
- Database: MongoDB

---

## Project Structure (simplified)

```
/backend
    /routes
    /utils
    /viva
    /ppt_evaluator
    /repo_evaluator
/frontend
    /src
         /components
         /pages
         /router
```

---

## Security & Safety

- Secrets are not stored in the codebase.
- File uploads (PDF/audio) are sanitized before processing.
- Repo evaluation is run in isolated environments and sandboxes.
- GitHub interactions are guarded; consider push protections and rate limits when integrating.

---

## Installation

Prerequisites: Python 3.10+, Node.js 16+/npm, MongoDB, and environment variables for Cloudinary / OpenAI keys.

Backend

```bash
cd backend
pip install -r requirements.txt
# Run the backend (example):
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

Frontend

```bash
cd frontenc
npm install
npm run dev
```

Notes: The repo uses `frontenc` as the frontend folder in this workspace. Adjust commands or paths if your local layout differs.

---

## Running the Evaluators (API examples)

All API endpoints below assume the backend base path is `/api` and you include an Authorization header when required.

### PPT Evaluation

- Upload endpoint (example): `POST /api/ppt/upload`
   - Accepts `.pdf` or `.pptx`.

### GitHub Repo Evaluation

- Request evaluation:

```
POST /api/repo/evaluate
Content-Type: application/json

{
   "repo": "https://github.com/user/project"
}
```

The response contains a score and a breakdown by areas (quality, docs, security, architecture).

### Viva Mode

- Start from frontend UI: click **Start Interview** on a participant screen.
- The session opens full-screen; AI asks prompts, records responses, and returns a transcript and score after completion.

---

## Teams & Leaderboard (example endpoints)

- Create team: `POST /api/dev/events/{event_id}/teams/create` (form: `teamName`)
- Join team: `POST /api/dev/events/{event_id}/teams/join` (form: `teamId`)
- My team: `GET /api/dev/events/{event_id}/my-team`
- Registered events: `GET /api/dev/registered`

These endpoints are provided by the EvalX backend to manage team registration flows used by the frontend developer/participant dashboard.

---

## Contribution

Contributions are welcome. Useful areas:

- New scoring metrics and evaluators
- Improving repo analysis (security, dependency, or architecture checks)
- Adding integrations (Zoom, Teams) for live interviews
- UI/UX improvements for judge dashboards and real-time leaderboards

Please open an issue or submit a PR with clear descriptions and tests where applicable.

---

## License

This project is released under the MIT License. See the `LICENSE` file for details.

---

## Why EvalX?

Judges and evaluators waste hours reading PPTs, digging through GitHub repos, and repeating viva questions. EvalX standardizes and automates these tasks so judges can focus on high-level decisions while the platform provides fair, repeatable, and explainable AI-powered scoring.

---

If you'd like, I can also:

- Add a short quickstart `README.md` in the `backend` and `frontenc` folders with environment variable references.
- Create a Postman collection or simple test script that exercises major endpoints (create/join team, run repo evaluation, upload PPT).

Pick one and I'll implement it next.
