import asyncio
import logging
import time

from playwright.async_api import (
    APIRequestContext,
    BrowserContext,
    Page,
)

from q_fasit.api.session_capture import (
    FasitSessionCapture,
    JOB_CENTER_BFF_HOST,
    FASIT_ORIGIN,
)

from q_fasit.functionality.launch import launch_fasit

from q_haderslev_vbo.playwright.browser_session import (
    BrowserSession,
)


logger = logging.getLogger(__name__)


class FasitSessionManager:
    """
    Håndterer en autentificeret FASIT-browsersession.

    Sessionen genbruges mellem API-kald.

    Cookies håndteres af Playwright, mens x-csrf
    og x-tenant registreres af FasitSessionCapture.
    """

    def __init__(
        self,
        credential_name: str = "DIRXOPS",
        headless: bool = True,
        debug: bool = False,
        fallback_lifetime_seconds: float = 15 * 60,
        expiry_margin_seconds: float = 60,
        capture_timeout_seconds: float = 30,
    ) -> None:

        if not (
            fallback_lifetime_seconds
            > expiry_margin_seconds >= 0
        ):
            raise ValueError(
                "Sessionens levetid skal være større "
                "end udløbsmarginen."
            )

        if capture_timeout_seconds <= 0:
            raise ValueError(
                "Capture timeout skal være større end nul."
            )

        self._credential_name = credential_name
        self._headless = headless
        self._debug = debug

        self._fallback_lifetime_seconds = (
            fallback_lifetime_seconds
        )

        self._expiry_margin_seconds = (
            expiry_margin_seconds
        )

        self._capture_timeout_seconds = (
            capture_timeout_seconds
        )

        self._session: BrowserSession | None = None
        self._page: Page | None = None
        self._context: BrowserContext | None = None
        self._capture: FasitSessionCapture | None = None

        self._expires_at: float = 0.0

        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # SESSIONSTATUS
    # ------------------------------------------------------------------

    def has_valid_session(self) -> bool:
        """
        Kontrollerer, om den lokale session kan genbruges.

        Serveren kan stadig have afsluttet sessionen,
        selvom denne kontrol returnerer True.
        """

        if self._session is None:
            return False

        if self._page is None:
            return False

        if self._page.is_closed():
            return False

        if self._context is None:
            return False

        if self._capture is None:
            return False

        if not self._capture.is_ready():
            return False

        if (
            time.monotonic()
            + self._expiry_margin_seconds
            >= self._expires_at
        ):
            return False

        return True

    def invalidate_session(self) -> None:
        """
        Markerer sessionen som ugyldig.

        Sessionen bliver fornyet ved næste kald
        til get_session().

        Metoden gentager ikke tidligere API-kald.
        """

        self._expires_at = 0.0

        logger.info(
            "FASIT-session markeret som ugyldig."
        )

    # ------------------------------------------------------------------
    # OPRETTELSE AF SESSION
    # ------------------------------------------------------------------

    async def _start_session(self) -> None:
        """
        Opretter en browsersession og logger ind i FASIT.

        Skal kaldes, mens session-managerens lock holdes.
        """

        logger.info(
            "Opretter autentificeret FASIT-session..."
        )

        self._session = BrowserSession(
            headless=self._headless,
            debug=self._debug,
        )

        self._capture = FasitSessionCapture()

        try:

            await self._session.start()

            self._page = await self._session.new_page()

            self._context = self._page.context

            # Overvåg requests inden login.

            self._capture.start(
                context=self._context,
            )

            await launch_fasit(
                page=self._page,
                session=self._session,
                credential_name=self._credential_name,
            )

            await self._page.wait_for_url(
                f"{FASIT_ORIGIN}/**",
                timeout=30000,
            )

            # Giv FASIT mulighed for at gennemføre
            # de indledende API-kald.

            if not self._capture.is_ready():

                try:

                    await self._capture.wait_for_session(
                        timeout_seconds=5,
                    )

                except RuntimeError:

                    logger.info(
                        "Sessionheaders endnu ikke "
                        "registreret. Genindlæser FASIT."
                    )

                    await self._page.reload(
                        wait_until="domcontentloaded",
                    )

            await self._capture.wait_for_session(
                timeout_seconds=(
                    self._capture_timeout_seconds
                ),
            )

            # Kontroller at browseren har cookies til BFF.

            cookies = await self._context.cookies(
                [f"https://{JOB_CENTER_BFF_HOST}"]
            )

            if not cookies:

                raise RuntimeError(
                    "FASIT-sessionen mangler cookies "
                    "til Jobcenter BFF."
                )

            # Lokalt estimat for sessionens levetid.
            # Dette er ikke serverens faktiske udløbstid.

            self._expires_at = (
                time.monotonic()
                + self._fallback_lifetime_seconds
            )

            logger.info(
                "FASIT-session er klar."
            )

        except BaseException:

            try:

                await self._close_session()

            except Exception:

                logger.warning(
                    "Oprydning efter fejlet "
                    "FASIT-login mislykkedes."
                )

            raise

    # ------------------------------------------------------------------
    # HENT OG FORNY SESSION
    # ------------------------------------------------------------------

    async def get_session(
        self,
    ) -> tuple[APIRequestContext, dict[str, str]]:
        """
        Returnerer en API-request-kontekst og headers.

        Hvis sessionen ikke findes, er lukket eller
        er udløbet, oprettes en ny automatisk.

        Output:
            APIRequestContext
            Dictionary med autentificeringsheaders
        """

        async with self._lock:

            if not self.has_valid_session():

                await self._close_session()

                await self._start_session()

            if self._context is None:
                raise RuntimeError(
                    "FASIT browserkontekst mangler."
                )

            if self._capture is None:
                raise RuntimeError(
                    "FASIT session capture mangler."
                )

            return (
                self._context.request,
                self._capture.get_headers(),
            )

    async def refresh_session(
        self,
    ) -> tuple[APIRequestContext, dict[str, str]]:
        """
        Lukker den eksisterende session og opretter
        en ny autentificeret session.

        Gentager ikke tidligere API-kald.
        """

        async with self._lock:

            logger.info(
                "Fornyer FASIT-session..."
            )

            await self._close_session()

            await self._start_session()

            if (
                self._context is None
                or self._capture is None
            ):

                raise RuntimeError(
                    "FASIT-session kunne ikke fornyes."
                )

            return (
                self._context.request,
                self._capture.get_headers(),
            )

    # --------------------------------------------------------------------
    # LEVETID
    # ------------------------------------------------------------------

    def get_remaining_lifetime(self) -> float:
        """
        Returnerer den resterende estimerede
        sessionslevetid i sekunder.
        """

        return max(
          0.0,
            self._expires_at - time.monotonic(),
        )

    # ------------------------------------------------------------------
    # OPRYDNING
    # ------------------------------------------------------------------

    async def _close_session(self) -> None:
        """
        Stopper session capture og lukker browseren.

        Skal kaldes, mens session-managerens lock holdes.
        """

        capture = self._capture
        session = self._session

        self._capture = None
        self._session = None
        self._page = None
        self._context = None
        self._expires_at = 0.0

        try:

            if capture is not None:

                await capture.stop()

        finally:

            if session is not None:

                await session.close()

    async def close(self) -> None:
        """
        Lukker session-managerens browser og
        fjerner autentificeringsheaders.
        """

        async with self._lock:

            await self._close_session()

            logger.info(
                "FASIT-session lukket."
            )