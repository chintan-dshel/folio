# Folio — QA Checklist

Functional test cases covering all critical paths. Run before any release.
Pass = behaviour matches expected. Fail = log the error and open a bug.

---

## 1. Startup & Configuration

| ID | Test | Steps | Expected | Pass/Fail |
|----|------|--------|----------|-----------|
| S-01 | App launches without error | Double-click `Run-Folio.bat` | Browser opens, sidebar renders, no red errors | |
| S-02 | Mode toggle works | Switch between "Claude API" and "Local Ollama" in sidebar | Sidebar fields update to match selected mode | |
| S-03 | Claude API key field is password-masked | Enter characters in API Key field | Characters shown as dots | |
| S-04 | Verify API Key — valid key | Enter valid Anthropic key, click Verify | Green "API key is valid." message | |
| S-05 | Verify API Key — invalid key | Enter "bad-key", click Verify | Red error message from Anthropic | |
| S-06 | Test Ollama — running | Ollama running with correct models, click Test | Green success for each step | |
| S-07 | Test Ollama — not running | Ollama stopped, click Test | Clear error: cannot connect | |
| S-08 | Test Ollama — model missing | Ollama running but model not pulled, click Test | Error names the missing model + pull command | |

---

## 2. PDF Ingestion

| ID | Test | Steps | Expected | Pass/Fail |
|----|------|--------|----------|-----------|
| I-01 | Process single PDF | Upload one PDF, click Process | "Indexed 1 file(s)" success message, file listed in sidebar | |
| I-02 | Process multiple PDFs | Upload 2 PDFs, click Process | "Indexed 2 file(s)" message, both files listed | |
| I-03 | Non-PDF file rejected | Upload a .docx or .txt file | Error: "not a PDF" | |
| I-04 | Empty upload | Click Process with no file | Error: "Upload at least one PDF" | |
| I-05 | Process clears chat history | Upload & process after existing Q&A session | Chat history clears, fresh session | |
| I-06 | Reset clears knowledge base | Click Reset | "Knowledge base cleared", indexed files list disappears | |
| I-07 | Re-process after reset | Reset, then upload and process again | Works cleanly, new indexed files listed | |
| I-08 | Scanned PDF (image-only) | Upload a scanned PDF with no text layer | Clear error: "No readable text found" | |
| I-09 | Large PDF (50+ pages) | Upload a long PDF | Processes without timeout; spinner active | |
| I-10 | No API key, click Process (Claude mode) | Leave API key empty, click Process | Error: "Paste your Anthropic API key" before attempting ingestion | |

---

## 3. Q&A — Ask Tab

| ID | Test | Steps | Expected | Pass/Fail |
|----|------|--------|----------|-----------|
| Q-01 | Question before processing | Type question without uploading PDFs | Chat input is disabled; info message shown | |
| Q-02 | Factual question with answer in PDF | Ask a question whose answer is clearly in the PDF | Correct answer streamed; Sources block shows correct file + page | |
| Q-03 | Question not in PDF | Ask about something not covered in the document | "I couldn't find that in the uploaded documents" | |
| Q-04 | Answer streams (not frozen) | Ask any question | Tokens appear progressively, not all at once | |
| Q-05 | Sources block always present | Ask any answerable question | Answer ends with Sources section listing file name and page(s) | |
| Q-06 | Multi-turn conversation | Ask 3 questions in sequence | Each answer is independent; chat history scrolls; no state bleed | |
| Q-07 | Special characters in question | Ask a question with commas, quotes, apostrophes | No crash; normal answer | |
| Q-08 | Very short question | Ask "What is this?" | Reasonable answer returned | |
| Q-09 | Multi-document question | Two PDFs indexed, ask cross-doc question | Sources from multiple files may appear | |

---

## 4. Synthesis — Synthesize Tab

| ID | Test | Steps | Expected | Pass/Fail |
|----|------|--------|----------|-----------|
| SY-01 | Synthesis tab disabled with no PDFs | Open Synthesize tab without processing | Info message: "Upload and process PDFs to unlock synthesis" | |
| SY-02 | Extract Key Themes — single doc | 1 PDF indexed, click "Extract Key Themes" | 5 themes listed with explanations and source reference | |
| SY-03 | Extract Key Themes — multi-doc | 2+ PDFs indexed, click "Extract Key Themes" | Themes reference multiple sources | |
| SY-04 | Compare disabled with 1 doc | 1 PDF indexed | Compare button disabled; caption warns about needing 2+ docs | |
| SY-05 | Compare Documents — valid | 2 PDFs indexed, enter topic, click Compare | Agreement / Disagreement / Synthesis sections rendered | |
| SY-06 | Compare with empty topic | Leave topic blank, click Compare | Button is disabled; no action taken | |
| SY-07 | Find Contradictions — disabled with 1 doc | 1 PDF indexed | Contradictions button is disabled | |
| SY-08 | Find Contradictions — multi-doc | 2+ PDFs indexed, click Find Contradictions | Structured contradictions or honest "no clear contradictions" message | |
| SY-09 | Result persists on rerun | Run a synthesis, then click Ask tab and back | Last synthesis result still shown | |
| SY-10 | Clear result button | After synthesis shown, click "Clear result" | Result disappears; buttons ready for new synthesis | |
| SY-11 | Synthesis streams | Run any synthesis with Claude mode | Tokens stream progressively | |

---

## 5. Error Handling & Edge Cases

| ID | Test | Steps | Expected | Pass/Fail |
|----|------|--------|----------|-----------|
| E-01 | Ollama crashes mid-session | Kill Ollama while asking a question | Friendly error message in chat, no app crash | |
| E-02 | Invalid Claude API key mid-session | Process PDFs, then change key to invalid, ask question | Auth error message shown in chat bubble | |
| E-03 | Network timeout (Claude API) | Disconnect network, ask question | Timeout error message, no crash | |
| E-04 | Vector store path is absolute | Run from a different CWD (e.g. Desktop) | chroma_db still found correctly in folio/ directory | |
| E-05 | Error detail expandable | Any error occurs | "Error detail" expander shows traceback for debugging | |

---

## 6. UX & Polish

| ID | Test | Steps | Expected | Pass/Fail |
|----|------|--------|----------|-----------|
| U-01 | Page title in browser tab | Launch app | Tab shows "Folio" with book icon | |
| U-02 | Sidebar branding | Open sidebar | "📖 Folio" with "Research Intelligence" caption | |
| U-03 | Processing status shows progress | Click Process | Status widget shows "Loading and chunking documents…" then complete | |
| U-04 | Spinner during retrieval | Ask a question | "Searching documents…" spinner visible before streaming starts | |
| U-05 | Wide layout | Open app in browser | Uses full browser width, not narrow column | |
