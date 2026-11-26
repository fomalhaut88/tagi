import re


def safe_markdown_v2(text: str) -> str:
    """
    Prepare the text for ParseMode.MARKDOWN_V2.
    """
    result = ""

    parts = re.split(
        r'(?<!\\)((?:\\\\)*)```(?:(\w*)\n)?(.*?)(?<!\\)((?:\\\\)*)```',
        text, flags=re.DOTALL
    )

    for ix in range(0, len(parts) - 1, 5):
        result += _escape_block(parts[ix] + parts[ix + 1])
        if lang := parts[ix + 2]:
            result += f"```{lang}\n{parts[ix + 3] + parts[ix + 4]}```"
        else:
            result += f"```{parts[ix + 3] + parts[ix + 4]}```"

    result += _escape_block(parts[-1])

    return result


def _escape_special(text: str):
    text = re.sub(r'(?<!\\)((?:\\\\)*)([\.\-\_\+\#\!\(\)])', r'\1\\\2', text)
    text = re.sub(r'\[(.+?)\]\\\((.*?)\\\)', r'[\1](\2)', text)
    return text


def _escape_block(text: str) -> str:
    result = ""
    parts = re.split(r'(?<!\\)((?:\\\\)*)`(.*?)(?<!\\)((?:\\\\)*)`', text)
    for ix in range(0, len(parts) - 1, 4):
        result += _escape_special(parts[ix] + parts[ix + 1])
        result += f"`{parts[ix + 2] + parts[ix + 3]}`"
    result += _escape_special(parts[-1])
    return result
