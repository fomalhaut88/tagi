from unittest import IsolatedAsyncioTestCase

from ollama import Message as OllamaMessage

from src.settings import settings
from src.llm import LLM


class TestLLM(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.llm = LLM(model=settings.ollama_model)
        await self.llm.init()

    async def asyncTearDown(self):
        await self.llm.close()
        del self.__dict__['llm']

    async def test_single(self):
        messages = [
            OllamaMessage(role='system', content="Your name is Tagi."),
            OllamaMessage(role='user', content="What is your name?"),
        ]
        resp = await self.llm.request(messages)
        self.assertIn("tagi", resp.content.lower())
