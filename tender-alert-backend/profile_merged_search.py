"""Acceptance profiler for live + active Supabase merged searches."""
import asyncio
import json

from fastapi import BackgroundTasks
from main import search_tenders, stop_gem_browser


async def main() -> None:
    for keyword in ("AI", "drone", "consultancy", "quantum sensor calibration"):
        result = await search_tenders(BackgroundTasks(), keyword=keyword, source_site="GeM Portal", page=1)
        print(json.dumps({"keyword": keyword, "source": result["source"], **result["metrics"],
                          "total_ms": result["timings"]["total_ms"], "live_contacted": not result["live_refresh_failed"]}), flush=True)
    await stop_gem_browser()


if __name__ == "__main__":
    asyncio.run(main())
