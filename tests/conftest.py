from types import SimpleNamespace
from typing import Any, Optional

import pytest

import src.assistant as assistant


class FakeResponses:
    """Stands in for client.responses and records every call."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.output_text = "Mocked model answer."
        self.error: Optional[Exception] = None

    def create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error

        return SimpleNamespace(output_text=self.output_text)


class FakeClient:
    def __init__(self) -> None:
        self.responses = FakeResponses()


@pytest.fixture(autouse=True)
def no_real_openai_client(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Make sure no test can reach the OpenAI API.

    A local .env may have set OPENAI_API_KEY at import time, so remove it and
    reset the cached client. Any model call that a test has not mocked then
    fails with a RuntimeError instead of making a network request.
    """

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(assistant, "_client", None)


@pytest.fixture
def fake_client(monkeypatch: pytest.MonkeyPatch) -> FakeClient:
    """Replace the OpenAI client with a fake that records calls."""

    client = FakeClient()
    monkeypatch.setattr(assistant, "_client", client)
    return client
