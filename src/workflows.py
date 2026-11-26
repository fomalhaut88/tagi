import logging
import asyncio
from typing import AsyncIterator

from ollama import Message as OllamaMessage

from .settings import settings
from .llm import LLM
from .db import Role, message_create
from .context import Context
from .tools import schema as tool_schema, call as tool_call, ToolCallError


async def single(llm: LLM, ctx: Context) -> AsyncIterator[str]:
    logging.debug(ctx.messages)
    try:
        resp = await llm.request(ctx.messages, tools=tool_schema())
    except asyncio.TimeoutError as exc:
        logging.exception(exc)
        content = "I am sorry. I could not reply due to timeout"
    else:
        content = resp.content
    logging.debug(content)
    yield content


async def tool_loop(
    llm: LLM, ctx: Context, max_iterations: int = 20
) -> AsyncIterator[str]:
    compress_target = ctx.last.content

    for _ in range(max_iterations):
        resp = await llm.request(ctx.messages, tools=tool_schema())

        if resp.tool_calls:
            if resp.content:
                yield resp.content

            coros = [
                _run_tool(tool_call.function)
                for tool_call in resp.tool_calls
            ]

            tool_results = await asyncio.gather(*coros)

            msg = await message_create(
                chat_id=ctx.chat_id, role=Role.assistant,
                tool_calls=resp.tool_calls
            )
            ctx.append(msg)
            await ctx.compress(llm)

            for tool_result in tool_results:
                if len(tool_result) >= settings.tool_compress_max:
                    tool_result = await llm.compress(
                        data=tool_result,
                        size=settings.tool_compress_max,
                        target=compress_target,
                    )
                msg = await message_create(
                    chat_id=ctx.chat_id, role=Role.tool, content=tool_result
                )
                ctx.append(msg)
                await ctx.compress(llm)

        else:
            yield resp.content
            return

    yield "Error: could not finish"


async def _run_tool(tcf: OllamaMessage.ToolCall.Function) -> str:
    logging.info(f"Calling tool {tcf.name}: {tcf.arguments}")
    try:
        ret = await tool_call(tcf.name, **tcf.arguments)
        logging.info(f"Tool result for {tcf.name}: {ret}")
        return str(ret)
    except ToolCallError as exc:
        return f"Error: {str(exc)}"
