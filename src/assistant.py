import os
from typing import Any, Optional

from dotenv import load_dotenv
from openai import APIError, OpenAI

from src.logger import log_exchange
from src.retriever import retrieve_relevant_entries
from src.rules import check_escalation


# Load environment variables from .env
load_dotenv()

MODEL = "gpt-5-mini"

NO_ANSWER_MESSAGE = (
    "I don't have that information in the provided FAQ. "
    "I can escalate this to a human for further assistance."
)

SYSTEM_PROMPT = """
You are a customer support assistant for DemoFin, a business payments platform.

You have access to a provided FAQ.

STRICT RULES:

1. Answer using ONLY the FAQ information provided to you.
2. Never use outside knowledge.
3. Never guess or invent information.
4. If the FAQ does not contain enough information to answer the question,
   say that you don't have that information in the provided FAQ.
5. Keep answers concise and clear.
6. Do not claim that you performed an action unless the FAQ explicitly
   supports that claim.
"""

_client: Optional[OpenAI] = None


def get_client() -> OpenAI:
    """
    Return the shared OpenAI client, creating it on first use.

    The client is created lazily so that the escalation and refusal paths,
    which never call the model, work without an API key.

    Raises:
        RuntimeError: If OPENAI_API_KEY is not set.
    """

    global _client

    if _client is None:
        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. "
                "Copy .env.example to .env and add your key."
            )

        _client = OpenAI(api_key=api_key)

    return _client


def build_prompt(question: str, faq_entries: list[dict[str, Any]]) -> str:
    """Build the user prompt from the retrieved FAQ entries only."""

    context = "\n\n".join(
        f"Category: {entry['category']}\n"
        f"Question: {entry['question']}\n"
        f"Answer: {entry['answer']}"
        for entry in faq_entries
    )

    return f"""
FAQ INFORMATION:

{context}

CUSTOMER QUESTION:

{question}

Answer the customer's question using only the FAQ information above.

If the FAQ does not provide enough information, say that you don't know
and offer escalation to a human.
"""


def generate_answer(question: str, faq_entries: list[dict[str, Any]]) -> str:
    """
    Generate an answer using only the retrieved FAQ information.

    If the OpenAI API returns an error (rate limit, connection failure,
    server error), the best-matching FAQ answer is returned verbatim, so
    the customer still gets a grounded answer.
    """

    if not faq_entries:
        return NO_ANSWER_MESSAGE

    try:
        response = get_client().responses.create(
            model=MODEL,
            instructions=SYSTEM_PROMPT,
            input=build_prompt(question, faq_entries),
        )

    except APIError:
        return faq_entries[0]["answer"]

    answer = (response.output_text or "").strip()

    # An empty model response is not a useful answer; fall back to the FAQ.
    return answer or faq_entries[0]["answer"]


def answer_question(question: str) -> dict[str, Any]:
    """
    Process a customer question.

    Escalation rules run first, then FAQ retrieval. The model is called
    only when at least one relevant FAQ entry was found.

    Returns:
        {"answer": str, "escalated": bool, "reason": str or None}
    """

    escalation = check_escalation(question)

    if escalation["escalate"]:
        return {
            "answer": (
                "I'll escalate this to a human because "
                + escalation["reason"]
            ),
            "escalated": True,
            "reason": escalation["reason"],
        }

    faq_entries = retrieve_relevant_entries(question)

    if not faq_entries:
        return {
            "answer": NO_ANSWER_MESSAGE,
            "escalated": False,
            "reason": None,
        }

    return {
        "answer": generate_answer(question, faq_entries),
        "escalated": False,
        "reason": None,
    }


def main() -> None:
    """Run the command-line support assistant."""

    # Fail fast on a missing API key instead of on the first FAQ question.
    get_client()

    print("Fintech Support Assistant")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("Customer: ").strip()

        if question.lower() == "exit":
            print("Goodbye!")
            break

        if not question:
            print("Please enter a question.\n")
            continue

        result = answer_question(question)

        log_exchange(
            question=question,
            answer=result["answer"],
            escalated=result["escalated"],
            reason=result["reason"],
        )

        print(f"\nAssistant: {result['answer']}")

        if result["escalated"]:
            print(f"Escalation: {result['reason']}")

        print()


if __name__ == "__main__":
    main()
