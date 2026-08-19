"""Manual live-search profiler; intentionally contacts the official GeM portal."""
import asyncio
import json

from services.gem_search import search_gem_tenders, stop_gem_browser


async def main() -> None:
    for keyword in ("drone", "drone", "consultancy", "solar", "manpower", "survey"):
        total, rows, timings = await search_gem_tenders(keyword)
        print(json.dumps({"keyword": keyword, "total": total, "shown": len(rows), **timings}), flush=True)
    await stop_gem_browser()


if __name__ == "__main__":
    asyncio.run(main())
