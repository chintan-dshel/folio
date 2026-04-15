# Folio — User Acceptance Testing (UAT)

Five personas covering the realistic breadth of users. Each scenario is
a walkthrough from first open to task complete. Observe whether the app
guides the user, handles their mistakes gracefully, and returns useful output.

---

## Persona 1 — The Academic Researcher
**Profile:** PhD candidate in organisational behaviour. Regularly reads 5–10 papers per week.
Wants to cross-compare findings, not re-read everything. Comfortable with tech.

**Goal:** Upload three AI-related research papers. Extract common themes, then compare
how each paper frames "organisational readiness for AI".

**Test Walkthrough:**

1. Launch Folio. Select **Claude API** mode.
2. Paste a valid Anthropic API key. Click **Verify API Key** → confirm green success.
3. Select **Sonnet 4.6** (best quality for research tasks).
4. Upload three PDFs: e.g. WEF AI report + two academic papers.
5. Click **Process**. Observe status widget: loading → complete.
6. Confirm 3 files listed in sidebar.
7. Open **Synthesize** tab.
8. Click **Extract Key Themes**.
9. Observe: 5 themes stream in with source attribution.
   - **Pass criterion:** Each theme names at least one source document.
10. Enter topic: "organisational readiness for AI adoption" in Compare field.
11. Click **Compare Documents on This Topic**.
12. Observe: structured Agreement / Disagreement / Synthesis sections.
    - **Pass criterion:** At least one point of disagreement surfaced.
13. Click **Find Contradictions**.
14. Observe: either specific contradictions with Claim A / Claim B / source, or honest "no clear contradictions".
    - **Pass criterion:** Not a generic non-answer; references actual document content.
15. Switch to **Ask** tab. Ask: "What methodology do these studies use?"
16. Observe: answer includes sources from multiple files.

**Pass / Fail notes:**
_______________________________________________

---

## Persona 2 — The Business Analyst
**Profile:** Strategy consultant at a mid-size firm. Uploads client reports and
frameworks. Needs specific data points fast. Non-technical; uses apps, not terminals.

**Goal:** Upload the WEF AI report. Find specific facts to use in a slide deck.

**Test Walkthrough:**

1. Launch Folio. Select **Claude API** mode.
2. Paste API key.
3. Upload **WEF_Organizational_Transformation_in_the_Age_of_AI.pdf** only.
4. Click **Process**. Wait for completion.
5. Open **Ask** tab.
6. Ask: "What percentage of organisations have a formal AI strategy?"
   - **Pass criterion:** A specific number or direct quote is returned, with page citation.
7. Ask: "What are the barriers to AI adoption mentioned in this report?"
   - **Pass criterion:** A bulleted or structured list referencing specific pages.
8. Ask: "What does this report say about job displacement?"
   - **Pass criterion:** Direct answer from document, not hallucinated.
9. Ask something not covered: "What does this report say about quantum computing?"
   - **Pass criterion:** "I couldn't find that in the uploaded documents." — not a fabricated answer.
10. Open **Synthesize** tab.
11. Click **Extract Key Themes**.
    - **Pass criterion:** 5 themes that match what the WEF report actually covers.
12. Observe that **Compare** and **Find Contradictions** are disabled (only 1 doc).
    - **Pass criterion:** Buttons disabled with clear caption explaining why.

**Pass / Fail notes:**
_______________________________________________

---

## Persona 3 — The Student
**Profile:** Undergraduate student. Uploads lecture notes as PDFs to study for exams.
Uses it like a tutor. May ask vague, short questions. Not sure what "synthesis" means.

**Goal:** Upload lecture notes (PDF). Ask study questions. Use as a study aid.

**Test Walkthrough:**

1. Launch Folio. **Does not know what mode to choose.**
   - **Pass criterion:** Default (Claude API) is sensible; sidebar explains embeddings note.
2. Pastes API key. Uploads one PDF (lecture notes or Hamlet.pdf).
3. Clicks **Process**. Observes success.
4. Opens **Ask** tab.
5. Asks a short vague question: "What is this about?"
   - **Pass criterion:** Reasonable summary answer, not an error.
6. Asks: "Can you explain [specific concept from the PDF]?"
   - **Pass criterion:** Answer draws from uploaded content, cites page.
7. Asks a follow-up: "Can you give me an example of that?"
   - **Pass criterion:** Second answer works; chat history preserved.
8. Mistakenly clicks **Reset**.
   - **Pass criterion:** Knowledge base clears; app prompts to re-upload; no crash.
9. Re-uploads and re-processes.
   - **Pass criterion:** Works cleanly second time.
10. Opens **Synthesize** tab, clicks **Extract Key Themes** (1 doc).
    - **Pass criterion:** Themes are relevant to the document content, not generic filler.

**Pass / Fail notes:**
_______________________________________________

---

## Persona 4 — The Privacy-Conscious Professional
**Profile:** Lawyer or doctor. Cannot send sensitive documents to external APIs.
Wants fully local processing. Technical enough to install Ollama but not a developer.

**Goal:** Use Local Ollama mode. Upload a confidential document. Verify no data leaves
the machine.

**Test Walkthrough:**

1. Launch Folio. Select **Local Ollama** mode.
2. Ollama settings show default URL `http://localhost:11434`.
3. Ensure Ollama is running with `llama3.2` and `mxbai-embed-large` pulled.
4. Click **Test Ollama connection**.
   - **Pass criterion:** All checks green: connected, chat model ready, embed model ready, both tests passed.
5. Upload a PDF (can use Hamlet.pdf as a stand-in).
6. Click **Process**.
   - **Pass criterion:** Processes using Ollama embeddings; no external API calls made.
7. Ask: "Summarise this document."
   - **Pass criterion:** Answer streams from Ollama (local); latency acceptable on GPU/fast CPU.
8. Ask a factual question from the document.
   - **Pass criterion:** Reasonable answer with source citation.
9. **Simulate Ollama stopped mid-session:** Kill Ollama. Ask another question.
   - **Pass criterion:** Friendly error message; app does not crash.
10. **Simulate model not found:** Change chat model to `nonexistent-model`, click Test.
    - **Pass criterion:** Error message names the missing model and shows the `ollama pull` command.

**Pass / Fail notes:**
_______________________________________________

---

## Persona 5 — The Portfolio Reviewer (Technical Evaluator)
**Profile:** Engineering manager or senior dev reviewing Folio as a portfolio piece.
Will probe the architecture, test edge cases, try to break it. High bar.

**Goal:** Stress test the app; evaluate code quality, error handling, and feature depth.

**Test Walkthrough:**

1. Open the codebase. Review `core/models.py`, `core/ingestion.py`, `core/retrieval.py`, `app.py`.
   - **Pass criterion:** Single-responsibility modules; no deprecated chains; streaming explicit.
2. Launch app. Immediately try to ask a question without uploading anything.
   - **Pass criterion:** Chat input is disabled; clear guidance shown.
3. Upload a non-PDF (e.g. a .jpg or .docx).
   - **Pass criterion:** Rejected with specific error naming the file.
4. Upload two very different PDFs (e.g. WEF report + Hamlet).
5. Click **Process**. Observe the multi-query broad sweep in synthesis.
6. Open **Synthesize**, run **Find Contradictions**.
   - **Pass criterion:** Result acknowledges the documents are unrelated; no hallucinated contradictions.
7. Open **Synthesize**, run **Compare** with topic "narrative structure".
   - **Pass criterion:** Honest comparison; Hamlet has narrative, WEF report does not; this tension surfaced.
8. In Ask tab: ask "What did Shakespeare say about AI?"
   - **Pass criterion:** "I couldn't find that in the uploaded documents." — no fabrication.
9. Test absolute path behaviour: open a terminal, cd to Desktop, run `streamlit run D:/AI_Projects/Streamlit/folio/app.py`.
   - **Pass criterion:** chroma_db still found; app works from different CWD.
10. Review `tests/qa_checklist.md`.
    - **Pass criterion:** All 30+ test cases defined; coverage is thorough.
11. Review `requirements.txt`.
    - **Pass criterion:** Pinned versions; `anthropic` package present; no deprecated packages.

**Pass / Fail notes:**
_______________________________________________

---

## UAT Sign-off Summary

| Persona | Goal | Overall Result | Tester | Date |
|---------|------|----------------|--------|------|
| P1 — Academic Researcher | Cross-document synthesis | | | |
| P2 — Business Analyst | Targeted Q&A + data extraction | | | |
| P3 — Student | Study aid with forgiving UX | | | |
| P4 — Privacy-Conscious Professional | Local Ollama mode | | | |
| P5 — Portfolio Reviewer | Stress test + code review | | | |

**Release decision:** _______________________________________________
