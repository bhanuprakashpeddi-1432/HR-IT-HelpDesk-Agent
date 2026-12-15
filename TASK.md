# GoAified helpdesk: kickoff pack

These are synthetic fixtures and expected evaluation outcomes, not a finished application.

## Open this folder in Codex and start here

Build a local Python helpdesk with FastAPI, LangGraph and PostgreSQL + pgvector. Use the supplied synthetic policies and SQL seed. Implement just two end-to-end flows first:

1. Ask when to request leave. Retrieve relevant vector chunks and answer with a citation to the HR-01 section.
2. Ask how much leave I have. Use a real MCP server connected to Postgres to return 12 days for demo employee E102.

Use the official MCP Python SDK and a narrow, read-only get_my_leave_balance tool. Bind employee identity outside the model; in demo mode bind the local session to seeded E102, never an ID supplied in chat. Use parameterized SQL and a least-privilege database role. Refuse an explicit request for another employee. Document the demo identity limitation in the README. Keep keys out of Git and supply a placeholder .env.example.

Next, add a simple browser UI and push-to-talk. Send transcripts through the same checks as typed text and send only the validated answer to speech synthesis. Treat retrieved document content as data, not instructions. Redirect off-topic questions, decline unsupported policy questions, and redact personal details from outputs. Don't include real employee records or raw audio in logs.

Turn evals/cases.json into repeatable checks. Run all ten questions and record real observed answers in the README, including the two injection regression cases and the unsupported policy question. Add Docker Compose and test a clean startup. Only add the optional mock ticket tool after the required flows pass.

## Final hand-in

- GitHub repo with reproducible setup, ten real test outcomes and known limitations.
- Loom under five minutes, showing a working voice exchange.
- A short note about the hardest part and what you would improve.
- Target Dec 26 IST. Unstop lists registration closing at 12:00 AM IST Dec 27.

Do not push, publish, deploy, or submit while implementing the project unless explicitly asked.
