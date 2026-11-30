import json

from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI

from app.core.config import settings


class LLMService:
    def __init__(self):
        provider = settings.llm_provider.strip().lower()
        if provider == "ollama":
            self.enabled = True
            self.model = ChatOpenAI(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                api_key="ollama",
                temperature=0.4,
                model_kwargs={"response_format": {"type": "json_object"}},
            )
            self.text_model = ChatOpenAI(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                api_key="ollama",
                temperature=0.4,
                max_tokens=128,
            )
        elif provider == "openai":
            self.enabled = bool(settings.openai_api_key)
            self.model = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.4,
                model_kwargs={"response_format": {"type": "json_object"}},
            ) if self.enabled else None
            self.text_model = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.4,
                max_tokens=128,
            ) if self.enabled else None
        elif provider == "demo":
            self.enabled = False
            self.model = None
            self.text_model = None
        else:
            raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")

    async def generate_json(self, prompt: str) -> dict:
        if not self.enabled:
            raise RuntimeError("LLM provider is set to demo mode")
        response = await self.model.ainvoke([HumanMessage(content=prompt)])
        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("```", 2)[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text)


llm_service = LLMService()
