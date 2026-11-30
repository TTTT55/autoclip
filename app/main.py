from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from engine.youtube import download_youtube
from engine.drive import download_drive
from engine.clipper import clip_video
from app.models import AIClipRequest
from app.campaigns import router as campaigns_router
from app.publishing import router as publishing_router
from engine.pipeline import start_job, get_job
import os

app = FastAPI(title="AutoClip AI API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(campaigns_router)
app.include_router(publishing_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/clip")
def clip(source: str, url: str, start: str, end: str):
    video = download_youtube(url) if source == "youtube" else download_drive(url)
    return {"file": clip_video(video, start, end)}


@app.post("/ai/clip")
def ai_clip(request: AIClipRequest):
    if request.campaign_url or request.campaign_title or request.campaign_brief:
        if not request.campaign_brief or not request.campaign_brief.strip():
            raise HTTPException(
                status_code=422,
                detail="Add the campaign brief before starting a campaign-aware clipping job.",
            )
    return {"job_id": start_job(request)}


@app.get("/ai/clip/{job_id}")
def ai_clip_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/download")
def download(file: str):
    # Only serve generated files under the AutoClip temp directory.
    root = os.path.realpath("temp")
    requested = os.path.realpath(file)
    if not requested.startswith(root + os.sep) or not os.path.isfile(requested):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(requested, filename=os.path.basename(requested), media_type="video/mp4")
