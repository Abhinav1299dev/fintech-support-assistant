from unittest.mock import Mock

import pytest
from openai import APIConnectionError

import src.assistant as assistant
from src.assistant import NO_ANSWER_MESSAGE, answer_question, generate_answer
from src.retriever import retrieve_relevant_entries
from src.rules import (
    check_escalation,
    contains_complaint,
    contains_transaction_problem,
    extract_amount,
)


def test_complaint_is_escalated():
    result = check_escalation("I want to file a complaint.")

    assert result["escalate"] is True
    assert "complaint" in result["reason"].lower()


def test_dissatisfied_customer_is_escalated():
    result = check_escalation("I am dissatisfied with your service.")

    assert result["escalate"] is True


def test_transaction_problem_is_escalated():
    result = check_escalation("My payment is stuck.")

    assert result["escalate"] is True
    assert "transaction" in result["reason"].lower()


def test_transaction_paraphrase_is_escalated():
    result = check_escalation("My transfer hasn't gone through.")

    assert result["escalate"] is True


def test_recipient_not_receiving_money_is_escalated():
    result = check_escalation(
        "The recipient did not receive the money."
    )

    assert result["escalate"] is True


def test_large_transfer_is_escalated():
    result = check_escalation("I want to transfer $75,000.")

    assert result["escalate"] is True
    assert "50,000" in result["reason"]


def test_large_amount_with_usd_is_escalated():
    result = check_escalation("Can I transfer 60,000 USD?")

    assert result["escalate"] is True


def test_large_amount_with_dollars_is_escalated():
    result = check_escalation("Can I send 75,000 dollars?")

    assert result["escalate"] is True


def test_50000_dollar_transfer_is_not_escalated():
    result = check_escalation("I want to transfer $50,000.")

    assert result["escalate"] is False
    assert result["reason"] is None


def test_amount_below_threshold_is_not_escalated():
    result = check_escalation("I want to transfer $49,999.")

    assert result["escalate"] is False


def test_amount_extraction_with_commas():
    assert extract_amount("$75,000") == 75000.0


def test_amount_extraction_with_usd():
    assert extract_amount("75,000 USD") == 75000.0


def test_amount_extraction_with_dollars():
    assert extract_amount("75,000 dollars") == 75000.0


def test_amount_extraction_without_amount():
    assert extract_amount("What is KYC?") is None


@pytest.mark.parametrize(
    "text, expected",
    [
        ("$50k", 50_000.0),
        ("$75K", 75_000.0),
        ("$1.5m", 1_500_000.0),
        ("75k USD", 75_000.0),
        ("2 million dollars", 2_000_000.0),
        ("transfer 60k", 60_000.0),
        ("$50,000.01", 50_000.01),
        ("transfer 50,000.01", 50_000.01),
        ("$75,000.", 75_000.0),
        ("\u20ac75,000", 75_000.0),
        ("\u00a360k", 60_000.0),
        ("75,000 EUR", 75_000.0),
        ("60k euros", 60_000.0),
        ("60,000 GBP", 60_000.0),
        ("60,000 pounds", 60_000.0),
    ],
)
def test_amount_extraction_formats(text, expected):
    assert extract_amount(text) == pytest.approx(expected)


def test_amount_extraction_returns_largest_amount():
    question = "I have $100 in my account but need to send $75,000."

    assert extract_amount(question) == 75_000.0


def test_amount_extraction_ignores_lone_dollar_sign_and_comma():
    assert extract_amount("Is $, a valid amount?") is None


def test_shorthand_amount_above_threshold_is_escalated():
    result = check_escalation("Can I send $75k to a supplier?")

    assert result["escalate"] is True
    assert "50,000" in result["reason"]


def test_shorthand_amount_at_threshold_is_not_escalated():
    result = check_escalation("Can I send $50k to a supplier?")

    assert result["escalate"] is False


def test_amount_just_above_threshold_is_escalated():
    result = check_escalation("I want to transfer $50,000.01.")

    assert result["escalate"] is True


def test_large_amount_is_escalated_when_smaller_amount_comes_first():
    result = check_escalation(
        "My balance is $100 and I want to transfer $75,000."
    )

    assert result["escalate"] is True


def test_large_euro_amount_is_escalated():
    result = check_escalation("Can I pay a supplier \u20ac75,000?")

    assert result["escalate"] is True
    assert "50,000" in result["reason"]


def test_pound_amount_at_threshold_is_not_escalated():
    result = check_escalation("Can I send \u00a350,000 to a supplier?")

    assert result["escalate"] is False


def test_complaint_detection():
    assert contains_complaint("I am unhappy with the service.") is True


def test_transaction_problem_detection():
    assert contains_transaction_problem(
        "The transfer is still processing."
    ) is True


def test_normal_question_is_not_escalated():
    result = check_escalation("What is KYC?")

    assert result["escalate"] is False


def test_kyc_question_is_retrieved():
    results = retrieve_relevant_entries("What is KYC?")

    assert len(results) > 0

    questions = [
        entry["question"].lower()
        for entry in results
    ]

    assert any("what is kyc" in question for question in questions)


def test_unknown_question_does_not_use_ai(fake_client):
    result = answer_question("Can I use DemoFin to buy a house?")

    assert result["escalated"] is False
    assert "don't have that information" in result["answer"].lower()
    assert fake_client.responses.calls == []


def test_escalated_question_does_not_use_ai(fake_client):
    result = answer_question("My payment is stuck.")

    assert result["escalated"] is True
    assert result["answer"].startswith("I'll escalate this to a human")
    assert fake_client.responses.calls == []


def test_faq_question_is_answered_from_retrieved_entries(fake_client):
    fake_client.responses.output_text = "  KYC means Know Your Customer.  "

    result = answer_question("What is KYC?")

    assert result == {
        "answer": "KYC means Know Your Customer.",
        "escalated": False,
        "reason": None,
    }

    assert len(fake_client.responses.calls) == 1
    call = fake_client.responses.calls[0]

    assert call["model"] == assistant.MODEL
    assert call["instructions"] == assistant.SYSTEM_PROMPT
    assert "What is KYC?" in call["input"]
    assert "Know Your Customer: the identity and business checks" in call["input"]


def test_api_error_falls_back_to_best_faq_answer(fake_client):
    fake_client.responses.error = APIConnectionError(request=Mock())
    entries = retrieve_relevant_entries("What is KYC?")

    answer = generate_answer("What is KYC?", entries)

    assert answer == entries[0]["answer"]


def test_empty_model_output_falls_back_to_best_faq_answer(fake_client):
    fake_client.responses.output_text = "   "
    entries = retrieve_relevant_entries("What is KYC?")

    answer = generate_answer("What is KYC?", entries)

    assert answer == entries[0]["answer"]


def test_generate_answer_without_entries_refuses(fake_client):
    assert generate_answer("Anything", []) == NO_ANSWER_MESSAGE
    assert fake_client.responses.calls == []


def test_missing_api_key_raises_clear_error():
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        assistant.get_client()


def test_empty_question_is_not_escalated():
    result = check_escalation("")

    assert result["escalate"] is False


def test_whitespace_question_is_not_escalated():
    result = check_escalation("   ")

    assert result["escalate"] is False