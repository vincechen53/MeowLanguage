# 喵哩龜兒子｜MeowLanguage

A bilingual, evidence-grounded cat photo interpretation prototype for a university generative AI project. 非商業學術展示：從單張貓咪照片觀察外觀、檢索文獻、視需要追問，保守推測可能情緒及不適線索。不是獸醫診斷、疼痛評分或情緒真值判定。

## Architecture｜系統架構

```mermaid
flowchart TD
  A[Photo + optional context] --> B[Gemini vision / P04-r1a-7]
  B --> C{Single cat and usable features?}
  C -->|No / uncertain count| D[Request new photo]
  C -->|At least 4 usable parts| E[Hybrid RAG / E5 + FAISS + BM25 + RRF]
  C -->|Under 4 parts, single cat| F[No emotion inference; discomfort cues only if supported]
  E --> G[LLM Planning + Python rules]
  F --> G
  G -->|Need context, max 5 questions| H[Ask user]
  H --> E
  G -->|Ready / insufficient evidence| I[Answer with references and limitations]
  I --> J[Optional follow-up retrieval]
```

- Seven parts: ears, eyes, whiskers, muzzle, head, body, fur. Tail excluded.
- 四組情緒：放鬆／滿足、感興趣／專注、害怕／緊張、挫折／受阻；證據不足可保留判斷。
- Gemini 3.1 Flash-Lite; P04-r1a-7; multilingual-e5-small; 33 runtime cards out of 36 reviewed cards; similarity cutoff 0.76; P06-v2.
- No model training. RAG embeds reviewed cards locally. Conversation and uploaded image are session-only in the app; image and necessary context are sent to Gemini API. API provider data handling is governed by its terms. No intentional persistent user-photo or conversation records in the app.
- FastAPI + HTML/CSS/JS；以密碼保護展示網站。正式展示使用 Modal Linux 雲端主機；Colab 只供部署 CLI，並非網站主機。

## Hosted demonstration｜Modal 雲端展示（建議）

- [MeowLanguage sign-in](https://vincechen53--meowlanguage-web.us-east.modal.run/login) — password-protected academic demonstration for authorized reviewers only. Username: `meow`; obtain the password separately from the owner.
- Deployment verified 2026-12-19 on Modal Starter. No payment method added; the observed account limit was US$1 of included monthly compute credits, not a promise of unlimited free operation. Do not enable billing or raise the budget without the owner's approval. Endpoint may be unavailable when credit is exhausted or the owner stops it.
- From a Linux/Colab CLI environment, install the official Modal SDK (`pip install modal`). Configure the workspace Token ID and Token Secret in protected environment variables `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` (e.g. Colab Secrets), never in a notebook cell or repository. In the Modal workspace `main`, create a custom Secret named `meowlanguage-secrets` with your own `GEMINI_API_KEY` and `MEOW_PASSWORD` (minimum 12 characters; strong and unique). Never commit the values.
- From this repository root, run `modal deploy --env main modal_deploy.py`. The wrapper explicitly mounts only the application files and academic knowledge cards; CPU Linux Python 3.12; 1 CPU, 4 GiB RAM, at most one container, scale-to-zero after 300 seconds. No need to keep a local PC or Colab open afterward. The first request may be slow; idle shutdown clears sessions and login cookies. Stop the application from the Modal dashboard if no longer needed.
- Windows Smart App Control blocked native Torch/FAISS DLLs in the owner's local environment; no security controls were disabled. The Windows instructions below are retained as an alternative only for compatible machines. Prefer the validated Modal route.

## Alternative: Run on Windows｜Windows 啟動（備用）

1. Install 64-bit Python 3.12 if absent: `winget install -e --id Python.Python.3.12`. Reopen PowerShell.
2. Open PowerShell in this repository directory. Run `powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1` (if blocked, review the file and follow your device's policy). The first setup downloads CPU PyTorch and dependencies. First start also downloads the E5 model. 有數 GB 下載及磁碟空間需求，實際大小依版本而異。
3. Run ` .\.venv\Scripts\python.exe start.py ` (without surrounding spaces). Enter your own Gemini API key and a strong, unique website password in the hidden prompts. Username: `meow`. Do not commit keys or passwords.
4. Wait for `READY`. In another PowerShell window, install Cloudflare's official cloudflared client if absent: `winget install -e --id Cloudflare.cloudflared`. Open a fresh terminal if necessary and run `cloudflared tunnel --url http://127.0.0.1:8000`.
5. Open the printed HTTPS URL, sign in, and test with an authorized photo. Share only with authorized reviewers, separately provide website password, and stop both terminals with Ctrl+C after use. The free temporary URL expires on restart; the host must stay online. 目前不開放大眾；待安全、授權、配額及隱私審核與專案所有者確認。
6. No paid plans are required by this setup; Gemini free quotas depend on account/model availability. Do not enable billing without the owner's approval. Do not use this as a production public service.

## Validation｜驗證及限制

- P04 seven-part feature match after review: 133/171 (~77.8%), retrospective recomputation, not a new image run or an emotion accuracy measure. Tail removed for poor performance. Mirror ambiguity remains a known limitation.
- P05 held-out bilingual retrieval test after calibration: Chinese 4/4, English 4/4, evidence-insufficient 4/4; small project-specific test set.
- P06: 10 + 4 offline rule tests passed; v2 prevents emotion claims for unknown context in observed test cases.
- P07: seven mocked service tests, Colab live smoke, two real public image calls, result/reference/follow-up/translation browser preview.
- P08: independent Modal HTTPS app, unauthorized access rejected, HTML sign-in and native file picker verified; a public photo with simulated context yielded 7/7 visible parts and interested/attentive; citation expansion, follow-up retrieval and English/Chinese output switching worked. This is one live acceptance case, not a feature accuracy or emotion ground-truth result. Evidence relevance (side-facing ears vs forward-facing reference), unknown-context UI flow, reset, real-phone operation and broader evaluation remain for P09.
- Not designed for diagnosis or production traffic. Context ambiguity, image quality, Gemini quota, session expiry, model hallucination and insufficient evidence can limit output.

## Files｜檔案
- `runtime.py`: accepted vision/RAG/planning pipeline.
- `app.py`, `service.py`, `static/`: API, session service, web UI.
- `data/prompt.txt`, `data/cards.jsonl`: approved prompt and reviewed academic cards. See SOURCES.md for rights and citation.
- `modal_deploy.py`: Linux CPU cloud deployment wrapper, unchanged accepted core pipeline.
- `start.py`, `setup.ps1`, `requirements.txt`, `test_service.py`: alternative local startup and reproducibility checks.

## Rights｜權利
Project source is provided for review; no general open-source license has been granted by its owner yet. Third-party model and paper content retain their own licenses. This knowledge base includes CC BY-NC 4.0 material: this build is intended for non-commercial academic use only. See [SOURCES.md](SOURCES.md). No copied paper PDFs or external photographs are included. Local source-file references in cards are provenance identifiers, not bundled files.