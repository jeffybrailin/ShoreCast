"""Attach one forecast proposal to an itinerary in the file store the API is using."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "api")))

os.environ.setdefault("PERSISTENCE", "file")
os.environ.setdefault("SENTINEL_EMBEDDED", "false")
os.environ.setdefault("GROQ_API_KEY", "")

from persistence.store import FileStore, set_store, data_dir
from routers.itinerary import propose_itinerary_revision

set_store(FileStore(data_dir()))


async def main():
    itinerary_id, signature = sys.argv[1], sys.argv[2]
    result = await propose_itinerary_revision(itinerary_id, {
        "signature": signature,
        "message": "Forecast threshold crossed. This is not an official swim bulletin.",
        "max_severity": "HIGH",
    })
    if not result.get("proposed") and not result.get("duplicate"):
        raise SystemExit(f"proposal was not stored: {result}")


if __name__ == "__main__":
    asyncio.run(main())
