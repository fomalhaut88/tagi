import io
import base64
import asyncio
import logging
from typing import Callable

import av
from telegram import Update, Message as TelegramMessage, constants
from telegram.ext import (
    Application, BaseHandler, ExtBot, ContextTypes, CommandHandler,
    MessageHandler, filters
)
from telegram.error import BadRequest

from .settings import settings
from .templates import (
    start_text, help_text, delete_text, welcome_text, forbidden_text,
    unsupported_text
)
from .markdown import safe_markdown_v2
from .llm import get as get_llm
from .db import Role, Chat, chat_get, chat_create, message_create, chat_remove
from .context import get_context
from .workflows import tool_loop as workflow


class HandlerManager:
    def __init__(self):
        self._handlers = []

    def register(self, handler_cls, **kwargs):
        assert issubclass(handler_cls, BaseHandler)

        def dec(callback: Callable) -> Callable:
            handler = handler_cls(callback=callback, block=False, **kwargs)
            self._handlers.append(handler)
            return callback

        return dec

    def attach(self, app: Application):
        for handler in self._handlers:
            app.add_handler(handler)


async def send_message(bot: ExtBot, chat_id: int, text: str):
    safe_text = safe_markdown_v2(text)
    try:
        await bot.send_message(
            chat_id=chat_id, text=safe_text,
            parse_mode=constants.ParseMode.MARKDOWN_V2
        )
    except BadRequest:
        logging.warning(text)
        await bot.send_message(chat_id=chat_id, text=text)


manager = HandlerManager()


@manager.register(CommandHandler, command='help')
async def help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_message(context.bot, update.effective_chat.id, help_text)


@manager.register(CommandHandler, command='start')
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_message(context.bot, update.effective_chat.id, start_text)


@manager.register(CommandHandler, command='delete')
async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await chat_remove(update.effective_chat.id)
    await send_message(context.bot, update.effective_chat.id, delete_text)


@manager.register(
    MessageHandler,
    filters=(filters.TEXT & ~filters.COMMAND) | filters.PHOTO | filters.VOICE,
)
async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    if chat := await chat_get(chat_id):
        await process(context.bot, chat, update.message)

    else:
        if check_token(update.message.text):
            await chat_create(chat_id)
            await send_message(context.bot, chat_id, welcome_text)
        else:
            await send_message(context.bot, chat_id, forbidden_text)


@manager.register(MessageHandler, filters=filters.ALL)
async def unsupported(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_message(context.bot, update.effective_chat.id, unsupported_text)


async def process(bot: ExtBot, chat: Chat, message: TelegramMessage):
    llm = get_llm()
    ctx = await get_context(chat.id, llm)

    content = message.text or message.caption or ""
    image_base64 = await extract_image_base64(bot, message)
    voice_base64 = await extract_voice_base64(bot, message)

    msg = await message_create(
        chat_id=chat.id, role=Role.user, content=content,
        image=image_base64, voice=voice_base64
    )
    ctx.append(msg)

    async for response_text in workflow(llm, ctx):
        msg = await message_create(
            chat_id=chat.id, role=Role.assistant, content=response_text
        )
        ctx.append(msg)
        await send_message(bot, chat.id, response_text)


def check_token(text: str) -> bool:
    return settings.APP_KEY in text


async def extract_image_base64(bot: ExtBot, message: TelegramMessage) -> str:
    if not message.photo:
        return None
    tg_file = await bot.get_file(message.photo[-1].file_id)
    buffer = io.BytesIO()
    await tg_file.download_to_memory(out=buffer)
    return base64.b64encode(buffer.getvalue()).decode()


async def extract_voice_base64(bot: ExtBot, message: TelegramMessage) -> str:
    if not message.voice:
        return None
    tg_file = await bot.get_file(message.voice.file_id)
    ogg_buffer = io.BytesIO()
    await tg_file.download_to_memory(out=ogg_buffer)
    wav_buffer = await asyncio.to_thread(ogg_to_wav, ogg_buffer)
    return base64.b64encode(wav_buffer.getvalue()).decode()


def ogg_to_wav(ogg_buffer: io.BytesIO) -> io.BytesIO:
    ogg_buffer.seek(0)
    wav_buffer = io.BytesIO()

    with av.open(ogg_buffer, mode="r") as source:
        if not source.streams.audio:
            raise ValueError("No audio stream found")

        with av.open(wav_buffer, mode="w", format="wav") as target:
            output_stream = target.add_stream(
                "pcm_s16le",
                rate=16000,
            )
            output_stream.layout = "mono"

            resampler = av.AudioResampler(
                format="s16",
                layout="mono",
                rate=16000,
            )

            for frame in source.decode(audio=0):
                for converted in resampler.resample(frame):
                    for packet in output_stream.encode(converted):
                        target.mux(packet)

            # Flush resampler
            for converted in resampler.resample(None):
                for packet in output_stream.encode(converted):
                    target.mux(packet)

            # Flush encoder
            for packet in output_stream.encode(None):
                target.mux(packet)

    return wav_buffer
