from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://travelmind:travelmind@localhost:5432/travelmind"
    llm_provider: str = "ollama"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2:3b"
    ollama_embedding_model: str = "nomic-embed-text"
    rag_embedding_provider: str = "ollama"
    rag_embedding_model: str = "text-embedding-3-small"
    rag_pdf_path: str = "/knowledge_base/07.LangChain-Memory-Human-Loop.pdf"
    rag_chroma_path: str = "/data/chroma"
    cors_origins: str = "http://localhost:5173,http://localhost"

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
