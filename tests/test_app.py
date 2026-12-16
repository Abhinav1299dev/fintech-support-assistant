import json

import pytest

import app as app_module
import src.logger as logger


@pytest.fixture
def log_path(tmp_path, monkeypatch):
    """Write the audit log to a temporary file instead of logs/."""

    path = tmp_path / "exchanges.jsonl"
    monkeypatch.setattr(logger, "LOG_PATH", path)
    return path


@pytest.fixture
def client(log_path):
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as test_client:
        yield test_client


def read_log(path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def test_home_page_renders(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Fintech Support Assistant" in response.data


def test_escalated_question_is_answered_and_logged(client, log_path, fake_client):
    response = client.post("/ask", json={"question": "  My payment is stuck.  "})

    assert response.status_code == 200

    body = response.get_json()
    assert body["question"] == "My payment is stuck."
    assert body["escalated"] is True
    assert "transaction" in body["reason"].lower()
    assert fake_client.responses.calls == []

    [entry] = read_log(log_path)
    assert entry["question"] == "My payment is stuck."
    assert entry["answer"] == body["answer"]
    assert entry["escalated"] is True
    assert entry["reason"] == body["reason"]
    assert entry["timestamp"]


def test_faq_question_is_answered_and_logged(client, log_path, fake_client):
    fake_client.responses.output_text = "KYC means Know Your Customer."

    response = client.post("/ask", json={"question": "What is KYC?"})

    assert response.status_code == 200
    assert response.get_json() == {
        "question": "What is KYC?",
        "answer": "KYC means Know Your Customer.",
        "escalated": False,
        "reason": None,
    }

    [entry] = read_log(log_path)
    assert entry["answer"] == "KYC means Know Your Customer."
    assert entry["escalated"] is False
    assert entry["reason"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": None},
        {"question": 123},
        ["What is KYC?"],
        "What is KYC?",
    ],
)
def test_invalid_payload_returns_400(client, log_path, payload):
    response = client.post("/ask", json=payload)

    assert response.status_code == 400
    assert response.get_json() == {"error": "Please provide a question"}
    assert not log_path.exists()


def test_non_json_body_returns_400(client):
    response = client.post("/ask", data="question=hi")

    assert response.status_code == 400


def test_unexpected_error_returns_500_without_details(client, log_path, monkeypatch):
    def fail(question):
        raise ValueError("secret internal detail")

    monkeypatch.setattr(app_module, "answer_question", fail)

    response = client.post("/ask", json={"question": "What is KYC?"})

    assert response.status_code == 500
    assert b"secret internal detail" not in response.data
    assert not log_path.exists()
