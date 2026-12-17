# Fintech Support Assistant

[![CI](https://github.com/Abhinav1299dev/fintech-support-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/Abhinav1299dev/fintech-support-assistant/actions/workflows/ci.yml)

A grounded customer-support assistant for a business payments platform. It answers only from an FAQ, says so when the FAQ has no answer, escalates complaints, payment problems and large transfers to a human, and writes every exchange to an audit log.

The FAQ describes **DemoFin**, a fictional platform used as sample data ([`data/faq.md`](data/faq.md)).

## Features

- **Grounded answers.** Relevant FAQ entries are retrieved first, and the model is given only those entries.
- **Refuses instead of guessing.** If no FAQ entry matches, the assistant replies "I don't have that information in the provided FAQ" and the model is never called.
- **Rule-based escalation before any model call:**
  - complaints and dissatisfaction
  - specific payment and transfer problems (stuck, failed, pending, not received)
  - amounts above **$50,000** (exactly $50,000 is not escalated)
- **Audit log.** Every answered question, the answer, whether it was escalated and why, is appended to a JSONL file.
- **Web UI and CLI.** A small Flask app with a JSON endpoint, and an interactive command-line mode.

## How it works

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
OpenAI model (retrieved FAQ entries only)
       │
       ▼
Answer ──▶ JSONL audit log
```

1. **Escalation rules** ([`src/rules.py`](src/rules.py)) check the question for complaint keywords, transaction-problem phrases and amounts. Amounts are recognised after a dollar, euro or pound sign (`$75,000`, `$75k`, `$1.5m`, `€75,000`, `£60k`), before a currency word (`60,000 USD`, `2 million dollars`, `75,000 EUR`, `60,000 pounds`), or after a verb such as `transfer` or `send` (`transfer 75000`). When a question contains several amounts, the largest one is checked.
2. **Retrieval** ([`src/retriever.py`](src/retriever.py)) parses `data/faq.md` into question/answer entries and scores them by keyword overlap with the customer's question, after removing stop words. An entry is used only if at least two meaningful words match, or if a single word makes up the whole question. Up to three entries are returned.
3. **Generation** ([`src/assistant.py`](src/assistant.py)) sends the retrieved entries and the question to `gpt-5-mini` through the OpenAI Responses API, with a system prompt that forbids outside knowledge. If the API returns an error or an empty response, the best-matching FAQ answer is returned verbatim instead.
4. **Logging** ([`src/logger.py`](src/logger.py)) appends one JSON object per exchange to `logs/exchanges.jsonl`.

## Design decisions

**Escalation rules run before the model.** The FAQ states that complaints and transfers above $50,000 are always reviewed by a person, and a specific failed or missing payment needs someone who can look at the account. Checking these with plain rules before retrieval means the decision is deterministic, covered by unit tests, costs nothing, and cannot be changed by how the model happens to read a question. The trade-off is that keyword rules can over-escalate a general question that uses a trigger phrase; for these categories, an unnecessary handover is a smaller problem than a missed one.

**Refuse instead of guess.** In a payments product, a confident wrong answer about limits, timings or verification can cost a customer money. When retrieval finds nothing, the assistant says it does not have the information and offers a human, without calling the model at all, so there is nothing for the model to invent. When it does call the model, the prompt restricts it to the retrieved entries. [`FAILURE_ANALYSIS.md`](FAILURE_ANALYSIS.md) shows this working as intended for questions the FAQ does not cover, such as pricing and Sunday transfers, and also where it costs coverage: paraphrased questions that keyword matching misses.

**Audit logging.** Support conversations in financial services need to be reviewable after the fact: what the customer asked, what they were told, and whether a person was brought in. Each exchange is written as one JSON line with a UTC timestamp, which is easy to append to, search and load for analysis. A logging failure is recorded server-side but does not stop the customer from getting an answer.

**Fallback to the FAQ text.** If the model is unavailable, the assistant returns the top-matching FAQ answer as written rather than an error. The answer is less tailored, but it is still grounded in the approved source.

The reasoning behind these choices, and what was hard about them, is described in [`PROCESS.md`](PROCESS.md).

## Getting started

Requires Python 3.11 (the version used in CI) and an OpenAI API key.

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then set OPENAI_API_KEY in .env
```

### Web app

```bash
python app.py
```

Open http://localhost:5000, or call the endpoint directly:

```bash
curl -s -X POST http://localhost:5000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is KYC?"}'
```

```json
{"question": "What is KYC?", "answer": "...", "escalated": false, "reason": null}
```

A missing or empty `question` returns `400`.

### Command line

```bash
python -m src.assistant
```

Both entry points stop at startup with an error explaining what to do if `OPENAI_API_KEY` is not set.

## Tests

```bash
python -m pytest
```

The tests do not need an API key or network access. The OpenAI client is replaced with a fake that records its calls, and the real key is removed from the environment for every test, so an unmocked model call fails instead of reaching the API.

Covered:

- **Escalation rules:** complaints, transaction-problem phrasings, the $50,000 boundary (`$50,000`, `$50k` and `$49,999` are not escalated; `$50,000.01` and `$75k` are), and questions with more than one amount.
- **Amount parsing:** commas, decimals, `USD`/`dollars`, `k`/`m`/`million` shorthand, and text with no amount.
- **Retrieval:** a direct FAQ question is found; an unrelated question is not.
- **Assistant:** refusals and escalations never call the model; only retrieved FAQ entries are sent in the prompt; API errors and empty responses fall back to the FAQ answer; a missing API key raises a clear error.
- **Web API:** responses for escalated and FAQ questions, audit-log records written by `/ask`, `400` for invalid payloads, and `500` without internal details on unexpected errors.

[`tests/manual_questions.txt`](tests/manual_questions.txt) lists questions used for manual checks against the live model. CI runs the automated suite on every push and pull request.

## Project structure

```text
.
├── app.py                    Flask app: web UI and POST /ask
├── data/
│   └── faq.md                DemoFin FAQ, the only knowledge source
├── src/
│   ├── assistant.py          Pipeline: rules, retrieval, model call; CLI entry point
│   ├── logger.py             JSONL audit log
│   ├── retriever.py          FAQ parsing and keyword retrieval
│   └── rules.py              Escalation rules and amount parsing
├── tests/
│   ├── conftest.py           Fake OpenAI client and test isolation
│   ├── test_app.py           Flask route and audit-log tests
│   ├── test_assistant.py     Rules, retrieval and assistant tests
│   └── manual_questions.txt  Questions for manual testing
├── FAILURE_ANALYSIS.md       Cases where the assistant falls short
├── PROCESS.md                Hardest decision, where work got stuck, tools used
├── .env.example              Environment variable template
└── requirements.txt
```

## Known limitations

- Retrieval is keyword-based, so some paraphrased questions are not matched and receive a refusal. [`FAILURE_ANALYSIS.md`](FAILURE_ANALYSIS.md) covers examples and proposes semantic retrieval with a confidence threshold.
- Escalation rules are phrase lists. They can escalate a general question that contains a trigger phrase, and can miss problem descriptions worded differently.
- Amount detection covers dollars, euros and pounds, and compares every amount to the $50,000 threshold at face value, without currency conversion. Other currencies (for example `₹50,00,000` or `75,000 CHF`) are only checked when the number directly follows a verb such as `transfer`.
- The audit log stores questions and answers as written, with no redaction, and the `/ask` endpoint has no authentication or rate limiting. Both would be needed before handling real customer data.

## License

[MIT](LICENSE)
