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
- 本機 FastAPI + HTML/CSS/JS；以密碼保護展示網站。網站不依賴 Colab；需有執行中的 Python 主機。

## Run on Windows｜Windows 啟動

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
- P07: seven mocked service tests, Colab live smoke, two real public image calls, result/reference/follow-up/translation browser preview. Real independent Windows host, native file picker, mobile and full test set remain pending until P08/P09 verification.
- Not designed for diagnosis or production traffic. Context ambiguity, image quality, Gemini quota, session expiry, model hallucination and insufficient evidence can limit output.

## Files｜檔案
- `runtime.py`: accepted vision/RAG/planning pipeline.
- `app.py`, `service.py`, `static/`: API, session service, web UI.
- `data/prompt.txt`, `data/cards.jsonl`: approved prompt and reviewed academic cards. See SOURCES.md for rights and citation.
- `start.py`, `setup.ps1`, `requirements.txt`, `test_service.py`: local startup and reproducibility checks.

## Rights｜權利
Project source is provided for review; no general open-source license has been granted by its owner yet. Third-party model and paper content retain their own licenses. This knowledge base includes CC BY-NC 4.0 material: this build is intended for non-commercial academic use only. See [SOURCES.md](SOURCES.md). No copied paper PDFs or external photographs are included. Local source-file references in cards are provenance identifiers, not bundled files.