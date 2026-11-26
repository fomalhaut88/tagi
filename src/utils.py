import re
import json
import inspect
from enum import Enum
from typing import Any, Callable

from ollama import Tool as OllamaTool


def enum_values(enum_cls: type[Enum]) -> list[str]:
    return [item.value for item in enum_cls]


def json_pack(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


def json_unpack(s: str) -> Any:
    return json.loads(s)


def ollama_resolve_tool_type(annotation: type) -> str:
    if annotation is str:
        return "string"
    elif annotation is int:
        return "integer"
    elif annotation is float:
        return "float"
    elif annotation is bool:
        return "boolean"
    else:
        raise ValueError(f"Unsupported annotation: {annotation}")


def extract_argument_description(argument: str, doc: str | None) -> str | None:
    if doc:
        if match := re.search(rf'\s+{argument}\s*:\s*(.*?)\s*\n', doc):
            return match.group(1)
    return None


def ollama_tool_property_from_argument_annotation(
    argument: str, annotation: type, doc: str | None
) -> OllamaTool.Function.Parameters.Property:
    return OllamaTool.Function.Parameters.Property(
        type=ollama_resolve_tool_type(annotation),
        description=extract_argument_description(argument, doc) or argument,
    )


def ollama_tool_parameters_from_func(
    func: Callable
) -> OllamaTool.Function.Parameters:
    required = []
    properties = {}

    signature = inspect.signature(func)
    for key, param in signature.parameters.items():
        if param.default is inspect.Parameter.empty:
            required.append(key)
        properties[key] = ollama_tool_property_from_argument_annotation(
            key, param.annotation, func.__doc__
        )

    return OllamaTool.Function.Parameters(
        required=required, properties=properties
    )


def ollama_tool_from_func(func: Callable) -> OllamaTool:
    return OllamaTool(
        function=OllamaTool.Function(
            name=func.__name__,
            description=(
                func.__doc__.strip().split('\n\n', 1)[0]
                if func.__doc__ else ""
            ),
            parameters=ollama_tool_parameters_from_func(func),
        )
    )


def _bool_from_string(s: str) -> bool:
    s = s.lower()
    if s in ('false', 'f', '0', ''):
        return False
    elif s in ('true', 't', '1'):
        return True
    else:
        raise ValueError(s)
