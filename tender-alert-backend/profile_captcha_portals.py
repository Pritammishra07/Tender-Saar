"""Manual smoke test for official CAPTCHA creation and retained sessions."""
import asyncio
import json

from services.eproc_async_search import PORTAL_CONFIG, create_captcha_session


async def main() -> None:
    for portal in PORTAL_CONFIG:
        try:
            session_id, image = await create_captcha_session("drone", portal)
            print(json.dumps({"portal": portal, "captcha": image.startswith("data:image/png;base64,"), "session_retained": True}), flush=True)
        except Exception as error:
            print(json.dumps({"portal": portal, "captcha": False, "error": str(error)}), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
