import os
import threading
import traceback
import uuid

from .youtube import download_youtube
from .drive import download_drive
from .transcription import transcribe
from .ai_clipper import select_clips
from .render import render_clip
from . import job_store


job_store.initialize()


def start_job(request):
    job_id = str(uuid.uuid4())
    payload = request.model_dump() if hasattr(request, "model_dump") else dict(request)
    job_store.create(job_id, payload)
    threading.Thread(target=run_job, args=(job_id, payload), daemon=True).start()
    return job_id


def run_job(job_id, request):
    workdir = os.path.join("temp", job_id)
    try:
        os.makedirs(workdir, exist_ok=True)

        def setp(progress, stage):
            job_store.update(job_id, progress=progress, stage=stage, status="processing")

        setp(5, "downloading")
        if request.get("source", "youtube") == "youtube":
            video = download_youtube(request["url"], workdir)
        else:
            video = download_drive(request["url"], workdir)

        setp(25, "transcribing")
        transcript = transcribe(video, request.get("language"))

        setp(50, "finding campaign-relevant moments")
        campaign_context = {
            "title": request.get("campaign_title"),
            "url": request.get("campaign_url"),
            "brief": request.get("campaign_brief"),
        }
        clips = select_clips(
            transcript,
            request.get("max_clips", 5),
            request.get("min_duration", 20),
            request.get("max_duration", 60),
            campaign_context=campaign_context,
        )
        job_store.update(job_id, clips=clips)

        total = max(1, len(clips))
        for i, clip in enumerate(clips):
            clip["file"] = render_clip(
                video,
                clip["start"],
                clip["end"],
                transcript["words"],
                request.get("aspect_ratio", "9:16"),
                request.get("caption_style", "word_pop"),
                workdir,
            )
            job_store.update(
                job_id,
                clips=clips,
                progress=50 + int((i + 1) / total * 45),
                stage=f"rendering clip {i + 1}/{total}",
                status="processing",
            )

        job_store.update(job_id, progress=100, stage="complete", status="complete", clips=clips)
    except Exception as exc:
        # Keep the API response concise; detailed diagnostics stay in server logs.
        traceback.print_exc()
        job_store.update(job_id, status="error", stage="failed", error=str(exc)[:1000])


def get_job(job_id):
    return job_store.get(job_id)
