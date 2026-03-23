"""LLM orchestrator - provider-agnostic interface with streaming."""
from typing import AsyncGenerator, List, Dict, Optional
from app.core.config import settings


class LLMOrchestrator:
    def __init__(
        self,
        provider: str = None,
        model: str = None,
        openai_api_key: str = None,
        anthropic_api_key: str = None,
    ):
        self.provider = provider or settings.DEFAULT_LLM_PROVIDER
        self.model = model or settings.DEFAULT_LLM_MODEL
        self.openai_api_key = openai_api_key or settings.OPENAI_API_KEY
        self.anthropic_api_key = anthropic_api_key or settings.ANTHROPIC_API_KEY

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant. Answer based on the provided context.",
        context: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> str:
        """Generate response (non-streaming)."""
        full_prompt = f"{system_prompt}\n\nContext:\n{context}\n\nQuestion: {prompt}\n\nAnswer:" if context else f"{system_prompt}\n\n{prompt}"
        return await self._generate_internal(full_prompt, temperature, max_tokens)

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful AI assistant. Answer based on the provided context.",
        context: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[str, None]:
        """Stream response tokens."""
        full_prompt = f"{system_prompt}\n\nContext:\n{context}\n\nQuestion: {prompt}\n\nAnswer:" if context else f"{system_prompt}\n\n{prompt}"
        async for chunk in self._generate_stream_internal(full_prompt, temperature, max_tokens):
            yield chunk

    async def _generate_internal(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        if self.provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.openai_api_key)
            response = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""
        elif self.provider == "anthropic":
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=self.anthropic_api_key)
            msg = await client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
            return msg.content[0].text if msg.content else ""
        else:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.openai_api_key)
            response = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""

    async def _generate_stream_internal(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> AsyncGenerator[str, None]:
        if self.provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.openai_api_key)
            stream = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        else:
            content = await self._generate_internal(prompt, temperature, max_tokens)
            yield content
