import asyncio
import logging

from dotenv import load_dotenv

from q_fasit.functionality.launch import launch_fasit
from q_haderslev_vbo.playwright.browser_session import BrowserSession


load_dotenv()

HEADLESS = False
CREDENTIAL_NAME = "DIRXOPS"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


async def main():

    session = BrowserSession(
        headless=HEADLESS,
        debug=True,
    )

    try:
        await session.start()

        page = await session.new_page()

        print("Starter FASIT...")

        await launch_fasit(
            page=page,
            session=session,
            credential_name=CREDENTIAL_NAME,
        )

        print("FASIT er åbnet.")
        print(f"Aktuel URL: {page.url}")

        await asyncio.to_thread(
            input,
            "Tryk Enter for at lukke browseren...",
        )

    except Exception:
        logger.exception("Launch af FASIT fejlede.")

        await asyncio.to_thread(
            input,
            "Tryk Enter for at lukke browseren...",
        )

        raise

    finally:
        await session.close()


if __name__ == "__main__":
    asyncio.run(main())