import ast
import uuid
import shutil
from pathlib import Path

from fastapi import FastAPI, UploadFile, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from separation import separate_stems
from midi_conversion import wav_to_midi

app = FastAPI()

WORK_DIR = Path("workdir")
WORK_DIR.mkdir(exist_ok=True)

app.mount("/files", StaticFiles(directory=str(WORK_DIR)), name="files")
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def index():
    return FileResponse("static/index.html")

# job_id -> status 文字列 (queued / separating / converting / done:{...} / error:{...})
job_status: dict[str, str] = {}


@app.post("/process")
async def process_audio(file: UploadFile, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    job_dir = WORK_DIR / job_id
    job_dir.mkdir(parents=True)

    input_path = job_dir / file.filename
    with open(input_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    job_status[job_id] = "queued"
    background_tasks.add_task(run_pipeline, job_id, input_path, job_dir)

    return {"job_id": job_id}


def run_pipeline(job_id: str, input_path: Path, job_dir: Path):
    try:
        job_status[job_id] = "separating"
        stems = separate_stems(input_path, job_dir)

        job_status[job_id] = "converting"
        midi_files = {}
        midi_out = job_dir / "midi"
        for stem_name, wav_path in stems.items():
            midi_path = wav_to_midi(wav_path, midi_out)
            midi_files[stem_name] = f"/files/{job_id}/midi/{midi_path.name}"

        job_status[job_id] = f"done:{midi_files}"

    except Exception as e:
        job_status[job_id] = f"error:{e}"


@app.get("/status/{job_id}")
async def get_status(job_id: str):
    status = job_status.get(job_id, "not_found")
    if status.startswith("done:"):
        midi_files = ast.literal_eval(status[5:])
        return {"status": "done", "midi_files": midi_files}
    return {"status": status}
