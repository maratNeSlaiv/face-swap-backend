import os
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

from face_swap import process_video_swap
from supabase_client import upload_to_supabase

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = FastAPI()

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "mkv"}


def allowed_file(filename, allowed):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed


@app.post("/api/v1/swap")
async def swap(
    source_image: UploadFile = File(...),
    target_video: UploadFile = File(...)
):
    if not allowed_file(source_image.filename, ALLOWED_IMAGE_EXTENSIONS):
        raise HTTPException(400, "Invalid image format")

    if not allowed_file(target_video.filename, ALLOWED_VIDEO_EXTENSIONS):
        raise HTTPException(400, "Invalid video format")

    job_id = str(uuid.uuid4())

    source_path = os.path.join(UPLOAD_DIR, f"{job_id}_src.jpg")
    target_path = os.path.join(UPLOAD_DIR, f"{job_id}_vid.mp4")
    output_path = os.path.join(OUTPUT_DIR, f"{job_id}.mp4")

    # 💾 сохраняем файлы
    with open(source_path, "wb") as f:
        shutil.copyfileobj(source_image.file, f)

    with open(target_path, "wb") as f:
        shutil.copyfileobj(target_video.file, f)

    try:
        # 🔥 основной пайплайн
        process_video_swap(
            source_image_path=source_path,
            target_video_path=target_path,
            output_video_path=output_path,
        )

        # ☁️ загрузка в Supabase
        public_url = upload_to_supabase(output_path, f"{job_id}.mp4")

        # 🧹 очистка
        os.remove(source_path)
        os.remove(target_path)
        os.remove(output_path)

        return JSONResponse({
            "status": "completed",
            "url": public_url
        })

    except Exception as e:
        raise HTTPException(500, str(e))