"""Choose the language model from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()


def get_llm():
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()

    if provider == "gemini":
        if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
            raise RuntimeError("Set GOOGLE_API_KEY in the .env file.")

        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            max_retries=2,
            timeout=60,
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "qwen2.5-coder:1.5b"),
            temperature=0,
            # Room for the schema of many tables plus the result rows.
            num_ctx=8192,
        )

    raise RuntimeError("LLM_PROVIDER must be 'gemini' or 'ollama'.")
