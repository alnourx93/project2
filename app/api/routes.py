"""API routes for the voice cloning web service."""

import os
import asyncio
from pathlib import Path
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Form
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from app.models.separator import AudioSeparator
from app.models.voice_cloner import VoiceCloner
from app.models.mixer import AudioMixer
from app.utils.audio_utils import generate_unique_id, get_audio_duration


router = APIRouter()

# Initialize models (lazy loading)
separator = None
voice_cloner = None
mixer = None

# Storage for job status
jobs = {}


class JobStatus(BaseModel):
    """Job status model."""
    job_id: str
    status: str  # 'processing', 'completed', 'failed'
    progress: int  # 0-100
    message: str
    result_file: Optional[str] = None
    error: Optional[str] = None


def get_models():
    """Lazy load models."""
    global separator, voice_cloner, mixer

    if separator is None:
        separator = AudioSeparator()

    if voice_cloner is None:
        voice_cloner = VoiceCloner()

    if mixer is None:
        mixer = AudioMixer()

    return separator, voice_cloner, mixer


@router.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Voice Cloning API",
        "version": "1.0.0",
        "endpoints": {
            "upload_song": "/api/upload-song",
            "upload_reference": "/api/upload-reference",
            "process": "/api/process",
            "status": "/api/status/{job_id}",
            "download": "/api/download/{file_id}"
        }
    }


@router.post("/upload-song")
async def upload_song(file: UploadFile = File(...)):
    """Upload a song file."""
    try:
        # Validate file type
        allowed_extensions = ['.mp3', '.wav', '.flac', '.ogg', '.m4a']
        file_ext = Path(file.filename).suffix.lower()

        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )

        # Generate unique ID
        file_id = generate_unique_id()
        upload_path = Path("uploads") / f"song_{file_id}{file_ext}"

        # Save file
        upload_path.parent.mkdir(parents=True, exist_ok=True)
        with open(upload_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Get duration
        duration = get_audio_duration(str(upload_path))

        return {
            "file_id": file_id,
            "filename": file.filename,
            "size": len(content),
            "duration": duration,
            "path": str(upload_path)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-reference")
async def upload_reference(
    file: UploadFile = File(...),
    separate_vocals: bool = Form(False)
):
    """
    Upload a reference voice file.

    Args:
        file: Audio file to upload
        separate_vocals: If True, automatically separate vocals from music (useful for song references)
    """
    try:
        # Validate file type
        allowed_extensions = ['.mp3', '.wav', '.flac', '.ogg', '.m4a']
        file_ext = Path(file.filename).suffix.lower()

        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )

        # Generate unique ID
        file_id = generate_unique_id()
        upload_path = Path("uploads") / f"reference_{file_id}{file_ext}"

        # Save file
        upload_path.parent.mkdir(parents=True, exist_ok=True)
        with open(upload_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Get duration
        duration = get_audio_duration(str(upload_path))

        final_path = str(upload_path)
        separated = False

        # If separation is requested, extract vocals only
        if separate_vocals:
            try:
                sep, _, _ = get_models()

                # Separate vocals from the reference audio
                sep_output_dir = Path("uploads") / f"separated_{file_id}"
                sep_output_dir.mkdir(parents=True, exist_ok=True)

                separated_files = await asyncio.to_thread(
                    sep.separate,
                    str(upload_path),
                    str(sep_output_dir)
                )

                # Use the vocals-only file as the reference
                final_path = separated_files['vocals']
                separated = True

            except Exception as e:
                print(f"Warning: Could not separate vocals from reference: {e}")
                # Continue with the original file if separation fails

        return {
            "file_id": file_id,
            "filename": file.filename,
            "size": len(content),
            "duration": duration,
            "path": final_path,
            "vocals_separated": separated,
            "original_path": str(upload_path) if separated else None
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/process")
async def process_song(
    background_tasks: BackgroundTasks,
    song_path: str = Form(...),
    reference_path: str = Form(...),
    pitch_shift: int = Form(0),
    vocal_gain: float = Form(1.0),
    instrumental_gain: float = Form(1.0)
):
    """
    Process a song with voice conversion.

    This starts a background job and returns a job ID.
    """
    try:
        # Validate paths
        if not os.path.exists(song_path):
            raise HTTPException(status_code=400, detail="Song file not found")

        if not os.path.exists(reference_path):
            raise HTTPException(status_code=400, detail="Reference file not found")

        # Generate job ID
        job_id = generate_unique_id()

        # Initialize job status
        jobs[job_id] = {
            "status": "processing",
            "progress": 0,
            "message": "Starting processing...",
            "result_file": None,
            "error": None,
            "created_at": datetime.now().isoformat()
        }

        # Start background processing
        background_tasks.add_task(
            process_audio_pipeline,
            job_id,
            song_path,
            reference_path,
            pitch_shift,
            vocal_gain,
            instrumental_gain
        )

        return {
            "job_id": job_id,
            "status": "processing",
            "message": "Processing started"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def process_audio_pipeline(
    job_id: str,
    song_path: str,
    reference_path: str,
    pitch_shift: int,
    vocal_gain: float,
    instrumental_gain: float
):
    """Background task for processing audio."""
    try:
        # Get models
        sep, vc, mix = get_models()

        # Update status
        jobs[job_id]["progress"] = 10
        jobs[job_id]["message"] = "Separating vocals from instrumental..."

        # Step 1: Separate vocals from instrumental
        output_dir = Path("outputs") / job_id
        output_dir.mkdir(parents=True, exist_ok=True)

        separated = await asyncio.to_thread(
            sep.separate,
            song_path,
            str(output_dir / "separated")
        )

        vocals_path = separated['vocals']
        instrumental_path = separated['instrumental']

        # Update status
        jobs[job_id]["progress"] = 40
        jobs[job_id]["message"] = "Converting voice..."

        # Step 2: Voice conversion
        converted_vocals_path = str(output_dir / "converted_vocals.wav")

        await asyncio.to_thread(
            vc.convert_voice,
            vocals_path,
            reference_path,
            converted_vocals_path,
            pitch_shift=pitch_shift
        )

        # Update status
        jobs[job_id]["progress"] = 70
        jobs[job_id]["message"] = "Mixing final audio..."

        # Step 3: Mix converted vocals with instrumental
        final_output_path = str(output_dir / "final_output.wav")

        await asyncio.to_thread(
            mix.mix,
            converted_vocals_path,
            instrumental_path,
            final_output_path,
            vocal_gain=vocal_gain,
            instrumental_gain=instrumental_gain
        )

        # Update status
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["message"] = "Processing completed!"
        jobs[job_id]["result_file"] = final_output_path

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)
        jobs[job_id]["message"] = f"Processing failed: {str(e)}"
        print(f"Error in job {job_id}: {e}")


@router.get("/status/{job_id}")
async def get_status(job_id: str):
    """Get the status of a processing job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    return jobs[job_id]


@router.get("/download/{job_id}")
async def download_result(job_id: str):
    """Download the processed audio file."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]

    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed. Status: {job['status']}"
        )

    if not job["result_file"] or not os.path.exists(job["result_file"]):
        raise HTTPException(status_code=404, detail="Result file not found")

    return FileResponse(
        job["result_file"],
        media_type="audio/wav",
        filename=f"voice_cloned_{job_id}.wav"
    )


@router.delete("/job/{job_id}")
async def delete_job(job_id: str):
    """Delete a job and its associated files."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    # Delete output directory
    output_dir = Path("outputs") / job_id
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)

    # Remove from jobs dict
    del jobs[job_id]

    return {"message": "Job deleted successfully"}


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "models_loaded": {
            "separator": separator is not None,
            "voice_cloner": voice_cloner is not None,
            "mixer": mixer is not None
        }
    }
