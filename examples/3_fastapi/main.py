"""A FastAPI application with a database that is configured in a file."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from config import ExampleConfig
from fastapi import FastAPI
from sqlalchemy import text

# one engine for the whole application, because it holds the connection pool
engine = ExampleConfig.get().sqlalchemy_config.create_async_engine()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Close the connections when the application stops."""
    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root() -> dict[str, str | int | None]:
    """Show the database and a value that the database reports."""
    async with engine.connect() as connection:
        busy_timeout = (await connection.execute(text("PRAGMA busy_timeout"))).scalar()
    return {"url": str(engine.url), "busy_timeout": busy_timeout}


def main() -> int:
    """Serve the application."""
    uvicorn.run(app)
    return 0
