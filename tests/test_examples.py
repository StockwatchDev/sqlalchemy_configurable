"""Tests that run the examples, so that they keep working."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).parent.parent / "examples"


def run_example(name: str, folder: Path, **env: str) -> list[str]:
    """Run an example the way that its documentation says, in a new process because they all have a 'config' module.
    Returns the lines that it prints."""
    command = [sys.executable, str(EXAMPLES / name), "-c", str(EXAMPLES / name / "config.toml")]
    environment = {key: value for key, value in os.environ.items() if key != "DATABASE_URL"} | env
    result = subprocess.run(
        command, capture_output=True, text=True, check=False, timeout=120, cwd=folder, env=environment
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def test_standalone(tmp_path: Path) -> None:
    """The first example uses query, which shows in the URL, and connect_args, which the database reports."""
    assert run_example("1_standalone", tmp_path) == [
        "url = sqlite://?check_same_thread=false",
        "busy_timeout = 10000",
    ]


@pytest.mark.parametrize(
    "env, url",
    [
        ({}, "sqlite://?cached_statements=64"),
        ({"DATABASE_URL": "sqlite:///from_env.db"}, "sqlite:///from_env.db"),
    ],
)
def test_in_your_own_config(env: dict[str, str], url: str, tmp_path: Path) -> None:
    """The second example takes the whole URL from the environment, and adds an argument in code to connect_args."""
    assert run_example("2_in_your_own_config", tmp_path, **env) == [
        f"url = {url}",
        "busy_timeout = 5000",
        "connection = ExampleConnection",
    ]


def test_fastapi() -> None:
    """The third example queries the database with an async engine; no server, the ASGI app is called."""
    pytest.importorskip("fastapi")
    script = f"""
import asyncio, json, sys
sys.path.insert(0, {str(EXAMPLES / "3_fastapi")!r})
sys.argv = ["x", "-c", {str(EXAMPLES / "3_fastapi" / "config.toml")!r}]
import config, main

async def call():
    sent = []
    async def receive():
        return {{"type": "http.request", "body": b"", "more_body": False}}
    async def send(message):
        sent.append(message)
    scope = {{"type": "http", "method": "GET", "path": "/", "query_string": b"", "headers": [], "scheme": "http",
              "server": ("test", 80), "client": ("test", 1), "root_path": "", "http_version": "1.1"}}
    await main.app(scope, receive, send)
    await main.engine.dispose()
    return sent

start, body = asyncio.run(call())
print(json.dumps([start["status"], json.loads(body["body"])]))
"""
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=False, timeout=120)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [
        200,
        {"url": "sqlite+aiosqlite://?check_same_thread=false", "busy_timeout": 10000},
    ]
