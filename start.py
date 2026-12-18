"""Start the accepted P07 pipeline on loopback. No secret is written to disk."""
from getpass import getpass
from pathlib import Path
import os
import sys

def main():
    if not sys.stdin.isatty():
        raise SystemExit("Run this in an interactive PowerShell terminal.")
    key = os.environ.pop("GEMINI_API_KEY", "") or getpass("Gemini API key (hidden): ").strip()
    if not key:
        raise SystemExit("Gemini API key required.")
    password = getpass("Website password (at least 12 characters, hidden): ")
    if len(password) < 12 or password != getpass("Confirm website password: "):
        raise SystemExit("Website password is too short or does not match.")
    try:
        import runtime
        import uvicorn
        from app import create_app
        root = Path(__file__).resolve().parent
        print("Loading embedding model and RAG index (first start downloads model files)...", flush=True)
        runtime.initialize(key, root / "data/cards.jsonl", root / "data/prompt.txt")
        print("READY: P04-r1a-7 / P06-v2 / 33 cards / threshold 0.76", flush=True)
        app = create_app(runtime, "meow", password)
        print("Local server: http://127.0.0.1:8000/login ; user: meow", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False,
                    log_level="warning", proxy_headers=False)
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print("Startup failed: " + type(exc).__name__ + ". Inspect dependencies or network; do not share secrets.", file=sys.stderr)
        raise SystemExit(1) from None

if __name__ == "__main__":
    main()