# Fintech Support Assistant

A grounded customer-support assistant for a business payments platform. It answers only from an FAQ, refuses when the FAQ has no answer, escalates complaints, payment problems and large transfers to a human, and logs every exchange for audit.

The FAQ describes **DemoFin**, a fictional platform used as sample data ([`data/faq.md`](data/faq.md)).

## Features

- **Grounded answers.** Retrieves matching FAQ entries first; the model may use only those entries.
- **Refuses instead of guessing.** If no FAQ entry matches, it says "I don't have that information" and never calls the model.
- **Rule-based escalation before any AI call:**
  - complaints and dissatisfaction
  - payment and transfer problems (stuck, failed, not received)
  - transfers above **$50,000** (exactly $50,000 is not escalated)
- **Audit log.** Every question, answer and escalation decision is written to a JSONL file.
- **Tests** for escalation rules, amount parsing, retrieval and the refusal path.

## Architecture

```text
Customer question
       │
       ▼
Escalation rules ──── escalate ───▶ Human review
       │
       ▼
FAQ retriever ─────── no match ───▶ "I don't have that information"
       │
       ▼
OpenAI model (FAQ entries only)
       │
       ▼
Answer ──▶ JSONL audit log
```

## Run it

```bash
pip install -r requirements.txt
echo "OPENAI_API_KEY=your-key" > .env
python app.py
```

Open http://localhost:5000.

## Tests

```bash
pytest -q
```

## Further reading

- [`FAILURE_ANALYSIS.md`](FAILURE_ANALYSIS.md): five cases where the assistant falls short, with root causes and fixes.
- [`PROCESS.md`](PROCESS.md): design decisions and how the project was built.
