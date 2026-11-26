from unittest import TestCase

from ollama import Tool as OllamaTool

from src.utils import (
    enum_values, ollama_resolve_tool_type, extract_argument_description,
    ollama_tool_property_from_argument_annotation,
    ollama_tool_parameters_from_func, ollama_tool_from_func
)
from src.db import Role


class TestUtils(TestCase):
    def test_enum_values(self):
        values = enum_values(Role)
        self.assertSetEqual(
            set(values), {'system', 'user', 'assistant', 'tool'}
        )

    def test_ollama_resolve_tool_type(self):
        self.assertEqual(ollama_resolve_tool_type(int), "integer")
        self.assertEqual(ollama_resolve_tool_type(float), "float")
        self.assertEqual(ollama_resolve_tool_type(str), "string")
        self.assertEqual(ollama_resolve_tool_type(bool), "boolean")

        with self.assertRaises(ValueError):
            ollama_resolve_tool_type(Role)

    def test_extract_argument_description(self):
        self.assertEqual(
            extract_argument_description("query", """
            Some general description.

            Args:

                query: Some query.
                url: Some URL.

            Result:

                str: String result.
            """),
            "Some query."
        )
        self.assertEqual(
            extract_argument_description("lower", """
            Some general description.

            Args:

                query: Some query.
                url: Some URL.

            Result:

                str: String result.
            """),
            None
        )
        self.assertEqual(extract_argument_description("query", None), None)

    def test_ollama_tool_property_from_argument_annotation(self):
        self.assertEqual(
            ollama_tool_property_from_argument_annotation(
                "query",
                str,
                """
                Some general description.

                Args:

                    query: Some query.
                    url: Some URL.

                Result:

                    str: String result.
                """
            ),
            OllamaTool.Function.Parameters.Property(
                type="string",
                description="Some query."
            )
        )

    def test_ollama_tool_parameters_from_func(self):
        def search_func(query: str, url: str = "http://localhost:3081") -> str:
            """
            Some general description.

            Args:

                query: Some query.
                url: Some URL.

            Result:

                str: String result.
            """
            return ""

        self.assertEqual(
            ollama_tool_parameters_from_func(search_func),
            OllamaTool.Function.Parameters(
                required=['query'],
                properties={
                    'query': OllamaTool.Function.Parameters.Property(
                        type="string",
                        description="Some query."
                    ),
                    'url': OllamaTool.Function.Parameters.Property(
                        type="string",
                        description="Some URL."
                    ),
                },
            )
        )

    def test_ollama_tool_from_func(self):
        def search_func(query: str, url: str = "http://localhost:3081") -> str:
            """
            Some general description.

            Args:

                query: Some query.
                url: Some URL.

            Result:

                str: String result.
            """
            return ""

        self.assertEqual(
            ollama_tool_from_func(search_func),
            OllamaTool(
                function=OllamaTool.Function(
                    name="search_func",
                    description="Some general description.",
                    parameters=OllamaTool.Function.Parameters(
                        required=['query'],
                        properties={
                            'query': OllamaTool.Function.Parameters.Property(
                                type="string",
                                description="Some query."
                            ),
                            'url': OllamaTool.Function.Parameters.Property(
                                type="string",
                                description="Some URL."
                            ),
                        },
                    ),
                )
            )
        )
