from app.core.config import settings
from app.services.llm_service import LLMService


def test_ollama_provider_is_enabled_without_api_key(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:3b")

    service = LLMService()

    assert service.enabled
    assert service.model.model_name == "llama3.2:3b"


def test_demo_provider_does_not_initialize_a_model(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "demo")

    service = LLMService()

    assert not service.enabled
    assert service.model is None
