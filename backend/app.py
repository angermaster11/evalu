import cloudinary
from cloudinary.uploader import upload
from cloudinary.utils import cloudinary_url
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from middlewares.auth_required import auth_required, organizer_required
from routes.auth import router as auth_router
from dotenv import load_dotenv
from routes.dashboard import router as orgRouter
from routes.ai_models.create_event import router as aiModelRouter
from routes.developer import router as devRouter
from routes.team import router as teamRouter
from routes.connect import router as connectRouter
from graph.github import router as githubRouter
from routes.interview import router as interviewRouter
from graph.ppt_evaluator import router as pptEvaluatorRouter
import os 

load_dotenv()

app = FastAPI()



cloudinary.config(
    cloud_name=os.getenv("CLOUD_NAME"),
    api_key=os.getenv("API_KEY"),
    api_secret=os.getenv("API_SECRET")
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth")
app.include_router(orgRouter,prefix="/api/org")
app.include_router(aiModelRouter,prefix="/api/ai-models")
app.include_router(devRouter,prefix="/api/dev")
app.include_router(teamRouter,prefix="/api/team")
app.include_router(connectRouter,prefix="/api/v1/connect")
app.include_router(pptEvaluatorRouter)
app.include_router(githubRouter,prefix="/api/github")
app.include_router(interviewRouter,prefix="/api/interview")
@app.get("/")
async def read_root():
    return {"message": f"Hello, World!"}




