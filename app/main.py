from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi import Request
from engine.youtube import download_youtube
from engine.drive import download_drive
from engine.clipper import clip_video
from app.models import AIClipRequest
from app.campaigns import router as campaigns_router
from app.publishing import router as publishing_router
from engine.pipeline import start_job, get_job
import os
import secrets

app = FastAPI(title="AutoClip AI API")

_API_KEY = os.getenv("AUTOCLIP_API_KEY", "").strip()
if os.getenv("AUTOCLIP_ENV", "development").lower() == "production" and not _API_KEY:
    raise RuntimeError("AUTOCLIP_API_KEY must be set when AUTOCLIP_ENV=production")


@app.middleware("http")
async def require_api_key(request: Request, call_next):
    if request.url.path != "/health" and _API_KEY:
        supplied = request.headers.get("X-API-Key", "")
        if not secrets.compare_digest(supplied, _API_KEY):
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=401, content={"detail": "A valid X-API-Key header is required."})
    response = await call_next(request)
    return response


# No cookie-based authentication is used by this API. Keep credentials disabled
# so wildcard development origins and explicitly configured production origins
# behave correctly in browsers.
_configured_origins = os.getenv("AUTOCLIP_CORS_ORIGINS", "*")
_allowed_origins = [
    origin.strip()
    for origin in _configured_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-API-Key"],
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
