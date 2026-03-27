from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
BUCKET_NAME = os.getenv("BUCKET_NAME")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def upload_to_supabase(file_path, filename=None):
    # ❌ проверка env
    if not SUPABASE_URL or not SUPABASE_KEY or not BUCKET_NAME:
        raise ValueError("Missing environment variables")

    # ❌ проверка файла
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    # ✅ если имя не передали — делаем уникальное
    if filename is None:
        filename = f"video_{os.urandom(4).hex()}.mp4"

    with open(file_path, "rb") as f:
        res = supabase.storage.from_(BUCKET_NAME).upload(
            path=filename,
            file=f,
            file_options={
                "content-type": "video/mp4",
                "upsert": "true"  # 🔥 важно
            }
        )

    # ❌ проверка ошибки от supabase
    if isinstance(res, dict) and "error" in res:
        raise RuntimeError(f"Upload failed: {res['error']}")

    # ✅ получаем URL
    public_url = supabase.storage.from_(BUCKET_NAME).get_public_url(filename)

    return public_url