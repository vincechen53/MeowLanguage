"""Modal deployment wrapper; no change to accepted MeowLanguage pipeline."""
from pathlib import Path
import modal

ROOT = Path(__file__).resolve().parent
APP_DIR = "/opt/meowlanguage"
MODEL = "intfloat/multilingual-e5-small"
app = modal.App("meowlanguage")

# Pre-cache the public embedding model during the image build, without secrets.
image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch==2.16.0", index_url="https://download.pytorch.org/whl/cpu")
    .pip_install(
        "fastapi==0.168.3", "uvicorn==0.58.0", "pillow==13.0.0",
        "numpy==2.5.5", "faiss-cpu==1.16.1", "transformers==5.27.1"
    )
    .env({"HF_HOME": "/opt/hf-cache", "TOKENIZERS_PARALLELISM": "false"})
    .run_commands(
        "python -c \"from transformers import AutoTokenizer, AutoModel; "
        "AutoTokenizer.from_pretrained('intfloat/multilingual-e5-small'); "
        "AutoModel.from_pretrained('intfloat/multilingual-e5-small')\""
    )
)
# Explicit allowlist: never upload local venv, original papers, photos, or Git history.
for name in (
    "app.py", "runtime.py", "service.py", "data/cards.jsonl", "data/prompt.txt",
    "static/app.js", "static/index.html", "static/styles.css", "SOURCES.md",
):
    image = image.add_local_file(ROOT / name, f"{APP_DIR}/{name}")

@app.function(
    image=image,
    cpu=1.0,
    memory=4096,
    min_containers=0,
    max_containers=1,
    scaledown_window=300,
    timeout=300,
    secrets=[modal.Secret.from_name("meowlanguage-secrets")],
)
@modal.concurrent(max_inputs=8)
@modal.asgi_app()
def web():
    import os
    import sys

    sys.path.insert(0, APP_DIR)
    import runtime
    from app import create_app

    password = os.environ["MEOW_PASSWORD"]
    key = os.environ["GEMINI_API_KEY"]
    if not key.strip() or len(password) < 12:
        raise RuntimeError("Missing API key or short website password.")
    runtime.initialize(key, Path(APP_DIR) / "data/cards.jsonl", Path(APP_DIR) / "data/prompt.txt")
    print("READY: P04-r1a-7 / P06-v2 / 33 cards / threshold 0.76", flush=True)
    return create_app(runtime, "meow", password)