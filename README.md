# tagi

AI chat in a Telegram bot.

A simple and extendable Python project that serves a Telegram bot and interacts with an LLM via the Ollama API based on predefined workflows. It can be built and run in Docker. You can easily customize the tool set, the workflows and Telegram handlers in the corresponding modules.

In the basic implementation, it keeps the chat messages, compresses them if the context is too long, calls tools sequentially until the user's request is satisfied.

## Production

Build the docker image:

```
docker build -t tagi .
```

Run a docker container (example):

```
docker run \
    --name="tagi-app" \
    --restart=always \
    --network host \
    -v tagi-data:/app/data \
    -e "LOG_LEVEL=INFO" \
    -e "APP_KEY=rapuZaidii0chahm9Aeno4phah2oucak" \
    -e "TELEGRAM_BOT_TOKEN=9522120236:Huh5joopatheutoaMiecaemoote3aegh7m" \
    -e "OLLAMA_ROOT=http://localhost:11434" \
    -e "OLLAMA_MODEL=gemma4:e4b-it-qat" \
    -e "OLLAMA_CONTEXT_LENGTH=16384" \
    -e "OLLAMA_THINK=1" \
    -e "OLLAMA_TEMPERATURE=0.5" \
    -e "OLLAMA_WORKERS=1" \
    -e "OLLAMA_CONTEXT_LENGTH=16384" \
    -e "SEARXNG_ROOT=http://localhost:3081" \
    -d tagi
```

Use `OLLAMA_KEY` if Ollama connection requires Bearer authorization. `TELEGRAM_BOT_TOKEN` should be obtained by https://t.me/BotFather.

## Usage

Once it is running, the bot will suggest you to provide the `APP_KEY` in the Telegram chat. After that you will have a conversation with the configured LLM. It supports:

- Chatting
- Tool calls (Python, Web)
- Image recognition
- Speech recognition

Commands:

- `/start` - start message.
- `/help` - help message.
- `/delete` - delete all the saved messages for this chat in the service Database (you will have to enter `APP_KEY` again). The model will no longer access the chat messages even if you see them in the history.

## Improvements

1. Add new tools in `src/tools.py`. Do not forget the docstring, because it is used to configure the tool meta information for LLM (description, arguments).
2. Implement custom LLM workflows in `src/workflows.py`.
3. Configure Telegram bot handlers in `src/handlers.py` (specify which workflow to use, for example).

## Development

Install the dependencies:

```
uv sync --all-extras
```

Run in development mode:

```
uv run main.py
```

PEP-8 check:

```
uv run flake8 . --exclude=.venv
```

Unit test:

```
uv run python -m unittest -v
```
