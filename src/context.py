from pydantic import TypeAdapter
from ollama import Message as OllamaMessage

from .settings import settings
from .templates import system_text
from .llm import LLM
from .db import (
    Message, chat_get_or_create, chat_last_messages, chat_update_summary
)


CONTEXT_LIMIT = int(settings.ollama_context_length * 0.5)


class Context:
    def __init__(self, chat_id: int):
        self._chat_id = chat_id
        self._summary = None
        self._recent = None
        self._messages = []

    @property
    def chat_id(self) -> int:
        return self._chat_id

    @property
    def messages(self) -> list[OllamaMessage]:
        result = []
        if system_text:
            result.append(OllamaMessage(
                role='system', content=system_text
            ))
        if self._summary:
            result.append(OllamaMessage(
                role='assistant', content=self._summary
            ))
        if self._recent:
            result.append(OllamaMessage(
                role='assistant', content=self._recent
            ))
        result.extend(self._get_ollama_messages())
        return result

    @property
    def last(self) -> OllamaMessage:
        return self._messages[-1].as_ollama_message()

    async def load(self):
        chat = await chat_get_or_create(self._chat_id)
        self._summary = chat.summary
        self._messages = await chat_last_messages(self._chat_id, limit=100)

    async def compress(self, llm: LLM):
        ix = self._split_messages()

        if ix > 0:
            ollama_messages = self._get_ollama_messages()[:ix]
            self._recent = await _llm_compress(llm, ollama_messages)

            ollama_messages.insert(0, OllamaMessage(
                role='assistant', content=self._summary
            ))
            ollama_messages.insert(1, OllamaMessage(
                role='assistant', content=self._recent
            ))
            self._summary = await _llm_compress(llm, ollama_messages)

            await chat_update_summary(self._chat_id, self._summary)

            del self._messages[:ix]

    def append(self, message: Message):
        self._messages.append(message)

    def _get_ollama_messages(self) -> list[OllamaMessage]:
        return [
            message.as_ollama_message()
            for message in self._messages
        ]

    def _split_messages(self) -> int:
        ix = len(self._messages) - 1
        ix_compress = None
        symbols = 0

        while ix > 0:
            if (
                self._messages[ix].created - self._messages[ix - 1].created
                > settings.compress_interval
            ):
                return ix

            data = self._messages[ix - 1].as_ollama_message().model_dump_json()
            symbols += len(data)

            if (
                ix_compress is None and symbols
                > settings.compress_rate * CONTEXT_LIMIT
            ):
                ix_compress = ix

            if symbols > CONTEXT_LIMIT:
                return ix_compress

            ix -= 1

        return 0


_context_mapping = {}


async def get_context(chat_id: int, llm: LLM) -> Context:
    if chat_id not in _context_mapping:
        _context_mapping[chat_id] = Context(chat_id)
        await _context_mapping[chat_id].load()
        await _context_mapping[chat_id].compress(llm)
    return _context_mapping[chat_id]


async def _llm_compress(llm: LLM, messages: list[OllamaMessage]) -> str:
    return await llm.compress(
        data=TypeAdapter(list[OllamaMessage]).dump_json(messages).decode(),
        size=500,
        target="most important facts and conclusions"
    )
