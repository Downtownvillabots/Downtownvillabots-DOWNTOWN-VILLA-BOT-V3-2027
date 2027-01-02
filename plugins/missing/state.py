"""Missing-finder storage: settings, custom buttons and scan history."""
from __future__ import annotations

import time
from typing import Any, Dict, List

from database import db_registry

DEFAULTS: Dict[str, Any] = {
    "default_industry": "hollywood",
    "movies_per_part": 25,
    "show_rating": True,
    "show_popularity": True,
    "show_lang_code": True,
    "include_year": True,
}


def _coll(name: str):
    db = db_registry.get_system_db()
    return None if db is None else db[name]


async def get_cfg() -> Dict[str, Any]:
    c = _coll("missing_config")
    doc = await c.find_one({"_id": "settings"}) if c is not None else None
    return {**DEFAULTS, **(doc or {})}


async def save_cfg(**fields: Any) -> None:
    c = _coll("missing_config")
    if c is not None:
        await c.update_one({"_id": "settings"}, {"$set": fields}, upsert=True)


async def get_buttons() -> List[Dict[str, str]]:
    return list((await get_cfg()).get("buttons") or [])


async def set_buttons(buttons: List[Dict[str, str]]) -> None:
    await save_cfg(buttons=buttons[:8])


async def log_scan(entry: Dict[str, Any]) -> None:
    c = _coll("missing_history")
    if c is not None:
        await c.insert_one({**entry, "at": time.time()})


async def recent_scans(limit: int = 15) -> List[Dict[str, Any]]:
    c = _coll("missing_history")
    if c is None:
        return []
    return await c.find().sort("at", -1).limit(limit).to_list(length=limit)


async def clear_history() -> int:
    c = _coll("missing_history")
    return 0 if c is None else (await c.delete_many({})).deleted_count
