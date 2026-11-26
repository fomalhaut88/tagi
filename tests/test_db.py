import warnings
from unittest import IsolatedAsyncioTestCase

from sqlalchemy.exc import IntegrityError

from src.db import (
    init as init_db, chat_create, chat_remove, chat_get, message_create,
    chat_last_messages, chat_update_summary, Role
)


TEST_CHAT_ID = 25


class TestDB(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await init_db()
        try:
            await chat_create(TEST_CHAT_ID)
        except IntegrityError:
            warnings.warn("could not create test chat, it already exists")

    async def asyncTearDown(self):
        await chat_remove(TEST_CHAT_ID)

    async def test_chat(self):
        chat = await chat_get(TEST_CHAT_ID)
        self.assertEqual(chat.id, TEST_CHAT_ID)

        await chat_update_summary(chat.id, "my summary")
        chat = await chat_get(TEST_CHAT_ID)
        self.assertEqual(chat.summary, "my summary")

        await chat_update_summary(chat.id, "")
        chat = await chat_get(TEST_CHAT_ID)
        self.assertEqual(chat.summary, "")

    async def test_messages(self):
        chat = await chat_get(TEST_CHAT_ID)
        await message_create(
            chat_id=chat.id, role=Role.user, content="Hi"
        )
        await message_create(
            chat_id=chat.id, role=Role.assistant,
            content="Hi. How can I help you?"
        )
        messages = await chat_last_messages(chat.id)
        self.assertEqual(len(messages), 2)
