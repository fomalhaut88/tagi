import io
import random
import logging
import traceback
import contextlib
from datetime import datetime
from typing import Any, Callable

import aiohttp
from ollama import Tool as OllamaTool

from .settings import settings
from .utils import json_pack, ollama_tool_from_func


class ToolError(Exception):
    pass


class ToolNotFound(ToolError):
    pass


class ToolCallError(ToolError):
    pass


class ToolMapping:
    def __init__(self):
        self._tools = {}
        self._funcs = {}

    def register(self, func: Callable) -> Callable:
        tool = ollama_tool_from_func(func)
        name = tool.function.name
        self._tools[name] = tool
        self._funcs[name] = func
        return func

    def as_schema(self) -> list[OllamaTool]:
        return list(self._tools.values())

    def get_func(self, name: str) -> Callable:
        if name not in self._funcs:
            raise ToolNotFound(name)
        return self._funcs[name]


_mapping = ToolMapping()


def schema() -> list[OllamaTool]:
    return _mapping.as_schema()


async def call(name: str, **kwargs) -> Any:
    func = _mapping.get_func(name)

    try:
        result = await func(**kwargs)
    except Exception as exc:
        logging.exception(exc)
        raise ToolCallError(*exc.args)
    else:
        return result


@_mapping.register
async def date() -> str:
    """
    Get the current date and time.

    Returns:

        str: Date and time in ISO format.
    """
    now = datetime.now().astimezone()
    return now.isoformat(timespec="seconds")


@_mapping.register
async def randint(lower: int, upper: int) -> int:
    """
    Generate a random integer from `lower` to `upper` inclusively.

    Args:

        lower: Lower bound.
        upper: Upper bound.

    Returns:

        int: Random integer.
    """
    return random.randint(lower, upper)


@_mapping.register
async def pyeval(expr: str) -> Any:
    """
    Evaluate a Python expression with `eval`.

    Args:

        expr: Python expression.

    Returns:

        Any: Calculated result.
    """
    # TODO: Include Python dependencies
    return eval(expr)


@_mapping.register
async def pyexec(code: str) -> str:
    """
    Execute Python code using the `exec` function.

    Args:

        code: Python code.

    Returns:

        str: Result stdout.
    """
    # TODO: Include Python dependencies
    buf = io.StringIO()

    with contextlib.redirect_stdout(buf):
        try:
            exec(code)
        except Exception:
            buf.write(traceback.format_exc())

    return buf.getvalue()


@_mapping.register
async def web_search(query: str) -> str:
    """
    Perform a web search for a single query.

    Args:

        query: Search query.

    Returns:

        str: Result JSON.
    """
    if not settings.searxng_root:
        raise ToolCallError(
            "Tool web_search is not configured properly: "
            "SEARXNG_ROOT is not set"
        )
    try:
        async with aiohttp.ClientSession(raise_for_status=True) as session:
            async with session.get(
                url=f"{settings.searxng_root}/search",
                params={
                    'q': query,
                    'format': "json",
                },
                timeout=settings.web_search_timeout,
            ) as resp:
                data = await resp.json()
                return json_pack(data)
    except Exception as exc:
        logging.exception(exc)
        return f"Error: {str(exc)}"


@_mapping.register
async def web_fetch(url: str) -> str:
    """
    Fetch the HTML of a single web page using its URL.

    Args:

        url: URL.

    Returns:

        str: HTML.
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url=url, timeout=settings.web_fetch_timeout
            ) as resp:
                html = await resp.text()
                return html
    except Exception as exc:
        logging.exception(exc)
        return f"Error: {str(exc)}"
