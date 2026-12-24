"""The one place to change the LLM or embedding model."""
import os

from app import config  # noqa: F401  (loads .env)


def get_chat_model(temperature: float = 0.2):
    from langchain_groq import ChatGroq

    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        temperature=temperature,
        api_key=os.getenv("GROQ_API_KEY"),
    )


def get_embeddings():
    # Imported here so the API process never loads the heavy embedding stack.
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
