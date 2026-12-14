import argparse
import asyncio
import logging
import os

from uuid import UUID

from dotenv import load_dotenv

from q_fasit.api.borger import hent_borger_id
from q_fasit.api.client import FasitApiClient
from q_fasit.api.session_manager import FasitSessionManager


# ---------------------------------------------------------------------------
# KONFIGURATION
# ---------------------------------------------------------------------------

CREDENTIAL_NAME = "DIRXOPS"
DEBUG = True


# ---------------------------------------------------------------------------
# LOGGING
# ---------------------------------------------------------------------------

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s [%(levelname)s] "
        "%(name)s: %(message)s"
    ),
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

async def main(headless: bool = False) -> None:

    test_cpr = os.getenv(
        "test_cpr",
        "",
    ).strip()

    if not test_cpr:

        raise RuntimeError(
            "Variablen test_cpr mangler i .env-filen."
        )

    session_manager = FasitSessionManager(
        credential_name=CREDENTIAL_NAME,
        headless=headless,
        debug=DEBUG,
        fallback_lifetime_seconds=15 * 60,
        expiry_margin_seconds=60,
        capture_timeout_seconds=30,
    )

    api_client = FasitApiClient(
        session_manager=session_manager,
    )

    try:

        print()
        print("=" * 65)
        print("TEST AF HENT_BORGER_ID")
        print("=" * 65)

        print(f"Headless: {headless}")

        # --------------------------------------------------------------
        # TEST 1: FREMSØG BORGER
        # --------------------------------------------------------------

        print()
        print("TEST 1: Fremsøger eksisterende borger...")

        citizen_id = await hent_borger_id(
            api_client=api_client,
            cpr=test_cpr,
            opret_borger_hvis_ikke_findes=False,
        )

        if not citizen_id:

            raise RuntimeError(
                "Der blev ikke returneret et citizenId."
            )

        # Kontroller at citizenId er et gyldigt UUID.
        UUID(citizen_id)

        print("Borger fundet: True")
        print("Gyldigt citizenId: True")

        print(
            "Session gyldig:",
            session_manager.has_valid_session(),
        )

        first_context, _ = (
            await session_manager.get_session()
        )

        # --------------------------------------------------------------
        # TEST 2: GENBRUG AF SESSION
        # --------------------------------------------------------------

        print()
        print("TEST 2: Gentager læsende borgeropslag...")

        second_citizen_id = await hent_borger_id(
            api_client=api_client,
            cpr=test_cpr,
            opret_borger_hvis_ikke_findes=False,
        )

        second_context, _ = (
            await session_manager.get_session()
        )

        same_citizen = (
            citizen_id == second_citizen_id
        )

        same_context = (
            first_context is second_context
        )

        print(
            "Samme citizenId:",
            same_citizen,
        )

        print(
            "Samme API-kontekst:",
            same_context,
        )

        if not same_citizen:

            raise RuntimeError(
                "Borgeropslagene returnerede forskellige id'er."
            )

        if not same_context:

            raise RuntimeError(
                "Den eksisterende session blev ikke genbrugt."
            )

        # --------------------------------------------------------------
        # SAMLET RESULTAT
        # --------------------------------------------------------------

        print()
        print("=" * 65)
        print("ALLE BORGEROPSLAGS-TESTS GENNEMFØRT")
        print("=" * 65)

        print("Automatisk FASIT-login: OK")
        print("Sessionsbaseret autentificering: OK")
        print("hent_borger_id(): OK")
        print("Validering af citizenId: OK")
        print("Genbrug af session: OK")
        print("Oprettelse af borger: DEAKTIVERET")

        print("=" * 65)

        if not headless:

            await asyncio.to_thread(
                input,
                "Tryk Enter for at afslutte...",
            )

    except Exception as error:

        logger.error(
            "Borgeropslag fejlede. Fejltype: %s",
            type(error).__name__,
        )

        raise

    finally:

        try:

            await api_client.close()

        finally:

            await session_manager.close()

        print(
            "Session gyldig efter lukning:",
            session_manager.has_valid_session(),
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--headless",
        action="store_true",
    )

    args = parser.parse_args()

    asyncio.run(
        main(headless=args.headless)
    )