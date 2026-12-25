# RC303 – Local AI Readiness Fix

Based on RC302. Prioritized user-reported WinError 10061 over planned character/scene architecture. Local LLM server is still external; no LLM runtime/model included. UI shows expected service failures in Vietnamese, lists discovered models, requires successful probe before enabling review, checks availability again before review and preserves existing rows if unavailable. Two rows for AI controls. A real closed TCP port test and simulated WinError 10061 included. No new dependencies. Windows GUI, real LLM inference, full suite and portable build unverified. RC303 planned character/scene intelligence and RC302 remaining tasks are not completed by this fix.

## Setup
Start a compatible local LLM server (e.g. LM Studio with a locally downloaded model), configure its actual port, enter http://127.0.0.1:<port>/v1/chat/completions, click Kiểm tra model and choose one from the list. Ordinary offline analysis and Word import do not require a server. A successful model listing is not a successful inference benchmark.
