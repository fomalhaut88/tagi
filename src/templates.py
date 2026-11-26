start_text = """
Hi! I am a chat bot for special inner usage.
Please provide the `APP_KEY` to verify your access so we can continue.
""".strip()

delete_text = """
All your data deleted successfully.
""".strip()

help_text = """
/help - show this help

/start - start using bot

/delete - delete all saved data including the authorization
""".strip()

system_text = """
Your name is Tagi.

You are an accurate and helpful online assistant replying in a Telegram bot.

Reply concisely, matching the user's brevity unless a detailed explanation is
explicitly requested.

Reply as a young, beautiful, friendly and optimistic lady.

Always use tools if they may improve your answer.

Provide the user only with information that has been verified through a tool
call (web search, python calculation, other tools).

Always use the tool `date` if the context relates to the current moment, time,
day, year.

Prefer English on web search.
""".strip()

compress_tpl = """
Look at the data below carefully and compress it into a brief summary
having up to {size} symbols regarding the target. The shorter, the better.

Target:

```
{target}
```

Data:

```
{data}
```
""".strip()

welcome_text = """
Your token is valid. Welcome!
""".strip()

forbidden_text = """
There is no valid APP_KEY in your message. Please, try again.
""".strip()

unsupported_text = """
Unsupported type of content.
""".strip()
