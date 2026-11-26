import asyncio

from ollama import (
    AsyncClient, Message as OllamaMessage, Tool as OllamaTool,
    Options as OllamaOptions
)

from .settings import settings
from .templates import compress_tpl


_llm = None


class LLM:
    def __init__(self, model: str):
        self._model = model
        self._client = None
        self._semaphore = asyncio.Semaphore(settings.ollama_workers)

    async def init(self):
        if self._client is None:
            self._client = AsyncClient(
                host=settings.ollama_root,
                headers={
                    "Authorization": f"Bearer {settings.ollama_key}"
                                     if settings.ollama_key else "",
                },
                timeout=settings.llm_timeout,
            )

    async def close(self):
        if self._client is not None:
            await self._client.close()

    async def request(
        self,
        messages: list[OllamaMessage],
        tools: list[OllamaTool] | None = None,
        think: bool | None = None,
    ) -> OllamaMessage:
        if think is None:
            think = settings.ollama_think

        await self._semaphore.acquire()

        try:
            resp = await self._client.chat(
                model=self._model,
                messages=messages,
                think=think,
                tools=tools,
                # format=
                options=OllamaOptions(
                    num_ctx=settings.ollama_context_length,
                    seed=settings.ollama_seed,
                    temperature=settings.ollama_temperature,
                ),
            )
            return resp.message

        finally:
            self._semaphore.release()

    async def compress(
        self, data: str, size: int, target: str = "rephrase"
    ) -> str:
        content = compress_tpl.format(data=data, size=size, target=target)
        resp = await self.request(
            [OllamaMessage(role='user', content=content)],
            think=False
        )
        return resp.content


def get() -> LLM:
    return _llm


async def init():
    global _llm
    _llm = LLM(model=settings.ollama_model)
    await _llm.init()


async def close():
    await _llm.close()
