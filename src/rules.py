import re
from typing import Optional, Dict, Any


# Words that commonly indicate a complaint.
COMPLAINT_KEYWORDS = [
    "complaint",
    "complain",
    "unhappy",
    "dissatisfied",
    "not satisfied",
    "terrible service",
    "bad service",
    "poor service",
    "worst service",
    "file a complaint",
    "raise a complaint",
    "make a complaint",
    "report your service",
]


# Phrases that indicate a transaction or payment problem.
TRANSACTION_PROBLEM_PHRASES = [
    "transaction failed",
    "transaction has failed",
    "transaction is failed",
    "transaction stuck",
    "transaction is stuck",
    "transaction pending",
    "transaction is pending",
    "transaction declined",
    "transaction was declined",
    "transaction rejected",
    "transaction was rejected",
    "transaction reversed",
    "transaction was reversed",
    "transaction missing",
    "transaction is missing",

    "payment failed",
    "payment has failed",
    "payment is failed",
    "payment stuck",
    "payment is stuck",
    "payment pending",
    "payment is pending",
    "payment declined",
    "payment was declined",
    "payment rejected",
    "payment was rejected",
    "payment reversed",
    "payment was reversed",
    "payment missing",
    "payment is missing",

    "transfer failed",
    "transfer has failed",
    "transfer is failed",
    "transfer stuck",
    "transfer is stuck",
    "transfer pending",
    "transfer is pending",
    "transfer declined",
    "transfer was declined",
    "transfer rejected",
    "transfer was rejected",
    "transfer reversed",
    "transfer was reversed",
    "transfer missing",
    "transfer is missing",

    "payment not received",
    "payment has not arrived",
    "payment hasn't arrived",
    "money not received",
    "money has not arrived",
    "money hasn't arrived",
    "funds not received",
    "funds have not arrived",
    "transfer not received",
    "transfer has not arrived",
    "transfer hasn't arrived",
    "recipient did not receive",
    "recipient has not received",
    "recipient hasn't received",

    "hasn't gone through",
    "has not gone through",
    "didn't go through",
    "did not go through",
    "still processing",
    "stuck in processing",
]


def normalize_question(question: str) -> str:
    """
    Normalize the question for more reliable matching.
    """
    if not isinstance(question, str):
        return ""

    question = question.lower().strip()

    # Replace different apostrophe styles with a normal apostrophe.
    question = question.replace("’", "'")

    # Replace punctuation with spaces, except the dollar sign.
    question = re.sub(r"[^\w\s$']", " ", question)

    # Remove extra spaces.
    question = re.sub(r"\s+", " ", question)

    return question


def contains_complaint(question: str) -> bool:
    """
    Check whether the customer is making a complaint.
    """
    normalized = normalize_question(question)

    return any(
        keyword in normalized
        for keyword in COMPLAINT_KEYWORDS
    )


def contains_transaction_problem(question: str) -> bool:
    """
    Check whether the question describes a transaction problem.
    """
    normalized = normalize_question(question)

    return any(
        phrase in normalized
        for phrase in TRANSACTION_PROBLEM_PHRASES
    )


# A number such as 75000, 75,000 or 75,000.50. It must start with a digit,
# so a lone comma after a dollar sign is not treated as an amount.
_NUMBER = r"(?P<number>\d[\d,]*(?:\.\d+)?)"

# Optional shorthand after the number: "50k", "1.5m", "2 million".
# Single-letter forms must follow the number directly ("50k", not "50 k").
_MULTIPLIER = (
    r"(?:\s*(?P<word>thousand|million|billion)\b"
    r"|(?P<abbr>k|m|mm|bn)\b)?"
)

AMOUNT_PATTERNS = [
    # Examples: $75,000, $ 75,000.50, $50k, $1.2m, €75,000, £60k
    re.compile(r"[$€£]\s*" + _NUMBER + _MULTIPLIER, re.IGNORECASE),

    # Examples: 75000 USD, 75,000 dollars, 75k USD, 2 million dollars,
    # 75,000 EUR, 60k euros, 60,000 GBP, 60,000 pounds
    re.compile(
        _NUMBER + _MULTIPLIER
        + r"\s*(?:usd|us dollars|dollars?|eur|euros?|gbp|pounds?)\b",
        re.IGNORECASE,
    ),

    # Examples: transfer 75000, send 75,000, move 60k
    re.compile(
        r"\b(?:transfer|send|move|deposit|withdraw)\s+(?:of\s+)?\$?\s*"
        + _NUMBER + _MULTIPLIER,
        re.IGNORECASE,
    ),
]

# Amounts strictly above this value are escalated to a human. Euro and pound
# amounts are compared at face value, without currency conversion.
LARGE_AMOUNT_THRESHOLD = 50_000

_MULTIPLIERS = {
    "k": 1_000,
    "thousand": 1_000,
    "m": 1_000_000,
    "mm": 1_000_000,
    "million": 1_000_000,
    "bn": 1_000_000_000,
    "billion": 1_000_000_000,
}


def extract_amount(question: str) -> Optional[float]:
    """
    Extract the largest monetary amount mentioned in a question.

    The largest amount is used so that a question mentioning several
    amounts ("I have $100 but need to send $75,000") is still checked
    against the escalation threshold correctly.

    Supported examples:
        $75,000
        $ 75,000
        $75000.50
        $50k, $1.5m
        €75,000, £60k
        75000 USD
        75,000 dollars
        75,000 EUR, 60,000 GBP
        2 million dollars
        transfer 75000

    Returns:
        The largest amount found, or None if no amount is found.
    """

    if not isinstance(question, str):
        return None

    amounts = []

    for pattern in AMOUNT_PATTERNS:
        for match in pattern.finditer(question):
            # _NUMBER guarantees digits, so this conversion cannot fail.
            amount = float(match.group("number").replace(",", ""))

            suffix = match.group("word") or match.group("abbr")

            if suffix:
                amount *= _MULTIPLIERS[suffix.lower()]

            amounts.append(amount)

    return max(amounts) if amounts else None


def requires_large_amount_escalation(question: str) -> bool:
    """
    Escalate only when the amount is greater than $50,000.

    $50,000 exactly does not trigger escalation.
    """
    amount = extract_amount(question)

    return amount is not None and amount > LARGE_AMOUNT_THRESHOLD


def check_escalation(question: str) -> Dict[str, Any]:
    """
    Determine whether a question must be escalated.

    Returns:
        {
            "escalate": bool,
            "reason": str or None
        }
    """

    if not isinstance(question, str) or not question.strip():
        return {
            "escalate": False,
            "reason": None
        }

    if contains_complaint(question):
        return {
            "escalate": True,
            "reason": "Complaint requires human review."
        }

    if contains_transaction_problem(question):
        return {
            "escalate": True,
            "reason": "Specific transaction problem requires human review."
        }

    if requires_large_amount_escalation(question):
        return {
            "escalate": True,
            "reason": "Requests above $50,000 require human review."
        }

    return {
        "escalate": False,
        "reason": None
    }


if __name__ == "__main__":
    test_questions = [
        "I want to file a complaint.",
        "My payment is stuck.",
        "My transfer hasn't gone through.",
        "The recipient did not receive the money.",
        "I want to transfer $75,000.",
        "I want to transfer $50,000.",
        "Can I send 60,000 USD?",
        "What is KYC?",
        "Can I use DemoFin to buy a house?",
    ]

    for question in test_questions:
        result = check_escalation(question)

        print(f"\nQuestion: {question}")
        print(f"Extracted amount: {extract_amount(question)}")
        print(f"Escalate: {result['escalate']}")
        print(f"Reason: {result['reason']}")