from unittest import IsolatedAsyncioTestCase

from src.tools import (
    call as tool_call, schema as tool_schema
)


class TestTools(IsolatedAsyncioTestCase):
    async def test_schema(self):
        schema = tool_schema()
        self.assertListEqual(schema[0].function.parameters.required, [])
        self.assertListEqual(schema[2].function.parameters.required, ['expr'])

    async def test_date(self):
        iso = await tool_call("date")
        self.assertRegex(
            iso, r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{1,2}:\d{2}$'
        )

    async def test_randint(self):
        x = await tool_call("randint", lower=5, upper=10)
        self.assertGreaterEqual(x, 5)
        self.assertLessEqual(x, 10)

    async def test_pyeval(self):
        res = await tool_call("pyeval", expr="2 + 2")
        self.assertEqual(res, 4)

    async def test_pyexec(self):
        res = await tool_call("pyexec", code="print(2 + 2)")
        self.assertEqual(res.strip(), '4')

    async def test_web_search(self):
        res = await tool_call("web_search", query="valery kipelov birthday")
        self.assertIn("july 12", res.lower())

    async def test_web_fetch(self):
        res = await tool_call("web_fetch", url="https://alexfomalhaut.com")
        self.assertIn("khlebushchev", res.lower())
