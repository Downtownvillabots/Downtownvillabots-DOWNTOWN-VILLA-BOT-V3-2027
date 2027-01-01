"""
Easy feature kit. A new feature is one file in plugins/features/.

    from core.feature import command

    @command("hello", help="Say hello")
    async def hello(client, message):
        await message.reply_text("Hello!")

The kit registers the handler, checks admin rights and catches errors, so a
bug in one feature never takes down the rest of the bot.
"""
from __future__ import annotations

import asyncio
import functools
import logging
from collections import defaultdict

from pyrogram import Client, filters

from core import config
from database import db_registry

logger = logging.getLogger("feature")

COMMANDS: dict[str, tuple[str, bool]] = {}      # name -> (help, admin only)
_listeners: dict[str, list] = defaultdict(list)
_tasks: set[asyncio.Task] = set()


def is_admin(user) -> bool:
    return bool(user) and user.id in config.ADMINS


def coll(name: str):
    """A MongoDB collection in the system database."""
    db = db_registry.get_system_db()
    if db is None:
        raise RuntimeError("system database is not available")
    return db[name]


def _safe(func, admin: bool):
    @functools.wraps(func)
    async def wrapper(client, update):
        if admin and not is_admin(update.from_user):
            return
        try:
            await func(client, update)
        except Exception:
            logger.exception("feature '%s' failed", func.__name__)
            try:
                text = "Something went wrong. The error was logged."
                if hasattr(update, "reply_text"):
                    await update.reply_text(text)
                else:
                    await update.answer(text, show_alert=True)
            except Exception:
                logger.debug("could not report the error", exc_info=True)
        update.stop_propagation()
    return wrapper


def command(name: str, *, help: str = "", admin: bool = False, private: bool = False):
    def decorate(func):
        COMMANDS[name] = (help, admin)
        flt = filters.command(name) & filters.incoming
        if private:
            flt &= filters.private
        return Client.on_message(flt, group=-10000)(_safe(func, admin))
    return decorate


def button(prefix: str, *, admin: bool = False):
    """Handle inline buttons whose callback_data starts with '<prefix>:'."""
    def decorate(func):
        flt = filters.regex(rf"^{prefix}:")
        return Client.on_callback_query(flt, group=-10000)(_safe(func, admin))
    return decorate


def on_event(event: str):
    def decorate(func):
        _listeners[event].append(func)
        return func
    return decorate


def emit(event: str, *args) -> None:
    """Run every listener of an event in the background."""
    async def run(func):
        try:
            await func(*args)
        except Exception:
            logger.exception("listener '%s' failed", func.__name__)

    for func in _listeners.get(event, ()):
        task = asyncio.create_task(run(func))
        _tasks.add(task)
        task.add_done_callback(_tasks.discard)
