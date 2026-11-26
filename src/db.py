import enum
from datetime import datetime

from pydantic import TypeAdapter
from sqlalchemy import (
    event, Index, Integer, DateTime, Text, ForeignKey, Enum, text, select,
    delete, update,
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship
)
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from ollama import Message as OllamaMessage, Image as OllamaImage

from .utils import enum_values
from .settings import settings


DATABASE_URL = f"sqlite+aiosqlite:///{settings.db_path}"


class Role(str, enum.Enum):
    system = 'system'
    user = 'user'
    assistant = 'assistant'
    tool = 'tool'


class Base(DeclarativeBase):
    pass


class Chat(Base):
    __tablename__ = "chat"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created: Mapped[datetime] = mapped_column(
        DateTime, nullable=False,
        server_default=text("(datetime('now', 'localtime'))")
    )
    summary: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default=""
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="chat", cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Message(Base):
    __tablename__ = "message"
    __table_args__ = (
        Index("ix_message_chat_created", "chat_id", "created"),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    created: Mapped[datetime] = mapped_column(
        DateTime, nullable=False,
        server_default=text("(datetime('now', 'localtime'))")
    )
    chat_id: Mapped[int] = mapped_column(
        ForeignKey("chat.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[Role] = mapped_column(
        Enum(
            Role, values_callable=enum_values, native_enum=False,
            create_constraint=True, name="message_role"
        ),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    image: Mapped[str | None] = mapped_column(Text, nullable=True)
    voice: Mapped[str | None] = mapped_column(Text, nullable=True)
    tool_calls: Mapped[str] = mapped_column(
        Text, nullable=False, default="null", server_default="null"
    )

    chat: Mapped["Chat"] = relationship(back_populates="messages")

    def as_ollama_message(self) -> OllamaMessage:
        images = []
        if self.image:
            images.append(OllamaImage(value=self.image))
        if self.voice:
            images.append(OllamaImage(value=self.voice))
        return OllamaMessage(
            role=self.role.value,
            content=self.content,
            images=images or None,
            tool_calls=TypeAdapter(
                list[OllamaMessage.ToolCall] | None
            ).validate_json(self.tool_calls),
        )


engine = create_async_engine(
    DATABASE_URL, pool_size=10, max_overflow=0, pool_timeout=60, echo=False
)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


async def init() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def chat_create(chat_id: int) -> Chat:
    chat = Chat(id=chat_id)
    async with AsyncSessionLocal() as session:
        session.add(chat)
        await session.commit()
    return chat


async def chat_remove(chat_id: int):
    async with AsyncSessionLocal() as session:
        query = delete(Chat).where(Chat.id == chat_id)
        await session.execute(query)
        await session.commit()


async def chat_get(chat_id: int) -> Chat:
    async with AsyncSessionLocal() as session:
        return await session.get(Chat, chat_id)


async def chat_get_or_create(chat_id: int) -> Chat:
    if chat := await chat_get(chat_id):
        return chat
    else:
        return await chat_create(chat_id)


async def chat_update_summary(chat_id: int, summary: str):
    async with AsyncSessionLocal() as session:
        query = update(Chat).where(Chat.id == chat_id).values(summary=summary)
        await session.execute(query)
        await session.commit()


async def chat_last_messages(chat_id: int, limit: int = 100) -> list[Message]:
    async with AsyncSessionLocal() as session:
        query = select(Message) \
            .where(Message.chat_id == chat_id) \
            .order_by(Message.created.desc()) \
            .limit(limit)
        result = await session.execute(query)
        messages = result.scalars().all()
        messages.reverse()
        return messages


async def message_create(
    chat_id: int, role: Role, content: str = "",
    image: str | None = None, voice: str | None = None,
    tool_calls: list[OllamaMessage.ToolCall] | None = None
) -> Message:
    tool_calls_json = TypeAdapter(
        list[OllamaMessage.ToolCall] | None
    ).dump_json(tool_calls).decode()
    message = Message(
        chat_id=chat_id, role=role, content=content, image=image, voice=voice,
        tool_calls=tool_calls_json
    )
    async with AsyncSessionLocal() as session:
        session.add(message)
        await session.commit()
    return message
