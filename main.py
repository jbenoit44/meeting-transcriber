import assemblyai as aai
import glob
import os
import time
import uuid
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import shutil
import tempfile

aai.settings.api_key = os.environ.get("ASSEMBLYAI_API_KEY", "")

SUPPORTED_EXTENSIONS = {"m4a", "mp4", "mp3", "wav", "ogg", "flac", "webm", "mov"}

app = FastAPI()

# In-memory job store: job_id -> {"status": ..., "transcript_path": ..., "error": ...}
jobs = {}


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("index.html", "r") as f:
        return f.read()


@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: .{ext}")

    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "uploading", "transcript_path": None, "error": None, "filename": file.filename}

    # Save upload to temp file
    suffix = f".{ext}"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    shutil.copyfileobj(file.file, tmp)
    tmp.close()

    # Launch transcription in background
    import threading
    threading.Thread(target=run_transcription, args=(job_id, tmp.name, file.filename), daemon=True).start()

    return JSONResponse({"job_id": job_id})


def run_transcription(job_id: str, tmp_path: str, original_filename: str):
    try:
        jobs[job_id]["status"] = "processing"
        config = aai.TranscriptionConfig(
            speech_models=["universal-3-pro", "universal-2"],
            speaker_labels=True,
        )
        transcriber = aai.Transcriber()
        transcript = transcriber.transcribe(tmp_path, config=config)

        if transcript.status == aai.TranscriptStatus.error:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["error"] = transcript.error
            return

        # Build transcript text
        lines = []
        for utt in transcript.utterances:
            minutes = utt.start // 1000 // 60
            seconds = utt.start // 1000 % 60
            lines.append(f"Speaker {utt.speaker} [{minutes}:{seconds:02d}]: {utt.text}\n")

        base_name = original_filename.rsplit(".", 1)[0]
        out_path = f"/tmp/{job_id}_{base_name}_transcript.txt"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["transcript_path"] = out_path
        jobs[job_id]["download_name"] = f"{base_name}_transcript.txt"

    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["error"] = str(e)
    finally:
        os.unlink(tmp_path)


@app.get("/status/{job_id}")
async def status(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JSONResponse({
        "status": job["status"],
        "error": job.get("error"),
        "filename": job.get("filename"),
    })


@app.get("/download/{job_id}")
async def download(job_id: str):
    job = jobs.get(job_id)
    if not job or job["status"] != "completed":
        raise HTTPException(status_code=404, detail="Transcript not ready")
    return FileResponse(
        job["transcript_path"],
        media_type="text/plain",
        filename=job["download_name"]
    )
