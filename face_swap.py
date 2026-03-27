import os
import cv2
import insightface
from insightface.app import FaceAnalysis
import onnxruntime as ort

# 🔥 глобальные модели (чтобы не грузились каждый раз)
face_app = None
swapper = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "inswapper_128.onnx")


def load_models():
    global face_app, swapper

    if face_app is None:
        face_app = FaceAnalysis(
            name="buffalo_l",
            providers=["CPUExecutionProvider"],  # ✅ CPU only
        )
        face_app.prepare(ctx_id=-1, det_size=(640, 640))  # ✅ CPU режим

    if swapper is None:
        swapper = insightface.model_zoo.get_model(
            MODEL_PATH,
            download=False,
            providers=["CPUExecutionProvider"],  # ✅ CPU only
        )


def process_video_swap(source_image_path, target_video_path, output_video_path):
    load_models()

    source_img = cv2.imread(source_image_path)
    if source_img is None:
        raise ValueError("Could not read source image")

    source_faces = face_app.get(source_img)
    if not source_faces:
        raise ValueError("No face found in source image")

    source_face = source_faces[0]

    cap = cv2.VideoCapture(target_video_path)
    if not cap.isOpened():
        raise ValueError("Could not open target video")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))

    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        faces = face_app.get(frame)
        result_frame = frame.copy()

        for target_face in faces:
            result_frame = swapper.get(
                result_frame,
                target_face,
                source_face,
                paste_back=True
            )

        out.write(result_frame)
        frame_idx += 1

    cap.release()
    out.release()

    return output_video_path