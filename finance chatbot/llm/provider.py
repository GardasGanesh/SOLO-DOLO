from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


@dataclass
class ModelConfig:
    provider: str  # "ibm" or "hf"
    model_id: str


class LLMProvider:
    def __init__(self, config: Optional[ModelConfig] = None):
        load_dotenv(override=True)
        provider = (config.provider if config else os.getenv("LLM_PROVIDER", "hf")).lower()
        model_id = (config.model_id if config else os.getenv("MODEL_ID", "mistralai/Mixtral-8x7B-Instruct-v0.1"))
        self.config = ModelConfig(provider=provider, model_id=model_id)

        self._client = None
        if self.config.provider == "ibm":
            self._init_ibm()
        else:
            self._init_stub()

    def _init_ibm(self):
        try:
            from ibm_watsonx_ai.foundation_models import Model
            from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
            from ibm_watsonx_ai import Credentials

            api_key = os.getenv("WATSONX_APIKEY")
            url = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
            project_id = os.getenv("WATSONX_PROJECT_ID")
            if not api_key or not project_id:
                raise RuntimeError("Missing WATSONX_APIKEY or WATSONX_PROJECT_ID in environment.")

            credentials = Credentials(url=url, api_key=api_key)
            params = {GenParams.DECODING_METHOD: "greedy", GenParams.MAX_NEW_TOKENS: 512}
            self._client = Model(model_id=self.config.model_id, credentials=credentials, params=params, project_id=project_id)
            self._mode = "ibm"
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize IBM watsonx client: {exc}")

    def _init_stub(self):
        self._mode = "stub"
        self._client = None

    def generate(self, prompt: str, persona: str = "professional") -> str:
        system_instruction = (
            "You are a certified personal finance assistant. Provide clear, actionable, and compliant guidance on savings, taxes, and investments. "
            "If asked for legal or tax-specific advice, include a disclaimer and suggest consulting a professional."
        )
        if persona == "student":
            voice = "Use simple words, brief paragraphs, and encouraging tone."
        else:
            voice = "Use concise, professional language with bullet points and short sections."

        fun = " playful, friendly vibe with tasteful emojis when appropriate." if os.getenv("FUN_MODE", "false").lower() in ("1","true","yes") else ""
        composed = f"System: {system_instruction} Also use{fun}\nPersona: {voice}\nUser: {prompt}\nAssistant:"

        if self._mode == "ibm":
            response = self._client.generate_text(prompt=composed)
            return (response or "").strip()
        else:
            # Lightweight offline fallback with optional fun mode
            fun = os.getenv("FUN_MODE", "false").lower() in ("1","true","yes")
            prefix = "🎉 " if fun else ""
            return (
                f"{prefix}Here are some helpful pointers:\n"
                "- Build an emergency fund (3–6 months).\n"
                "- Use tax-advantaged accounts first.\n"
                "- Prefer low-cost diversified index funds.\n"
                "- Prioritize paying off high-interest debt.\n"
                "This is educational info, not financial advice."
            )

