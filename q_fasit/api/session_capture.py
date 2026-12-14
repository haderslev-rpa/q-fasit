import asyncio
import logging

from urllib.parse import urlparse

from playwright.async_api import BrowserContext, Request


logger = logging.getLogger(__name__)


JOB_CENTER_BFF_HOST = "jobcenter-bff.schultzfasit.dk"
FASIT_ORIGIN = "https://haderslev.schultzfasit.dk"


class FasitSessionCapture:
    """
    Registrerer autentificeringsheaders fra FASITs
    eksisterende browsersession.

    Cookies håndteres af Playwrights BrowserContext.

    Autentificeringsværdier opbevares kun i hukommelsen
    og udskrives ikke i loggen.
    """

    def __init__(self) -> None:

        self._headers: dict[str, str] = {}

        self._ready = asyncio.Event()

        self._context: BrowserContext | None = None

        self._tasks: set[asyncio.Task] = set()

    # ------------------------------------------------------------------
    # START OG STOP
    # ------------------------------------------------------------------

    def start(
        self,
        context: BrowserContext,
    ) -> None:
        """
        Starter overvågning af browserkontekstens requests.
        Skal kaldes inden launch af FASIT.
        """

        if self._context is not None:
            raise RuntimeError(
                "Session capture er allerede startet."
            )

        self._context = context

        self._context.on(
            "request",
            self._on_request,
        )

        logger.info(
            "FASIT session capture startet."
        )

    async def stop(self) -> None:
        """
        Stopper overvågning og afslutter igangværende
        request-inspektioner.
        """

        if self._context is not None:

            self._context.remove_listener(
                "request",
                self._on_request,
            )

            self._context = None

        if self._tasks:

            await asyncio.gather(
                *tuple(self._tasks),
                return_exceptions=True,
            )

        self.clear()

        logger.info(
            "FASIT session capture stoppet."
        )

    # ------------------------------------------------------------------
    # REQUEST OVERVÅGNING
    # ------------------------------------------------------------------

    def _on_request(
        self,
        request: Request,
    ) -> None:

        parsed_url = urlparse(
            request.url
        )

        if parsed_url.scheme != "https":
            return

        if parsed_url.hostname != JOB_CENTER_BFF_HOST:
            return

        if request.method == "OPTIONS":
            return

        task = asyncio.create_task(
            self._inspect_request(request)
        )

        self._tasks.add(task)

        task.add_done_callback(
            self._tasks.discard
        )

    async def _inspect_request(
        self,
        request: Request,
    ) -> None:
        """
        Registrerer de nødvendige headers fra en
        autentificeret FASIT-request.
        """

        try:

            headers = await request.all_headers()

            csrf = headers.get(
                "x-csrf",
                "",
            ).strip()

            tenant = headers.get(
                "x-tenant",
                "",
            ).strip()

            has_cookie = bool(
                headers.get("cookie")
            )

            if not (
                csrf
                and tenant
                and has_cookie
            ):
                return

            is_first_capture = (
                not self._ready.is_set()
            )

            self._headers = {
                "x-csrf": csrf,
                "x-tenant": tenant,
                "accept": "application/json",
                "content-type": "application/json",
                "origin": FASIT_ORIGIN,
                "referer": f"{FASIT_ORIGIN}/",
            }

            self._ready.set()

            if is_first_capture:

                logger.info(
                    "FASIT sessionheaders registreret."
                )

        except Exception as error:

            logger.warning(
                "FASIT request kunne ikke undersøges: %s",
                type(error).__name__,
            )

    # ------------------------------------------------------------------
    # SESSIONSTATUS
    # ------------------------------------------------------------------

    def is_ready(self) -> bool:
        """
        Returnerer True, hvis de nødvendige headers
        er registreret.

        Bekræfter ikke i sig selv, at serverens
        session fortsat er gyldig.
        """

        return (
            self._ready.is_set()
            and bool(self._headers.get("x-csrf"))
            and bool(self._headers.get("x-tenant"))
        )

    async def wait_for_session(
        self,
        timeout_seconds: float = 30.0,
    ) -> None:
        """
        Venter på, at de nødvendige sessionheaders
        bliver registreret.
        """

        try:

            await asyncio.wait_for(
                self._ready.wait(),
                timeout=timeout_seconds,
            )

        except asyncio.TimeoutError as error:

            raise RuntimeError(
                "FASIT blev åbnet, men de nødvendige "
                "sessionheaders blev ikke registreret."
            ) from error

        if not self.is_ready():

            raise RuntimeError(
                "FASIT sessionheaders er ikke klar."
            )

    # ------------------------------------------------------------------
    # HEADERS
    # ------------------------------------------------------------------

    def get_headers(self) -> dict[str, str]:
        """
        Returnerer en kopi af de registrerede headers.

        Cookies medsendes automatisk af Playwright,
        når API-kaldet foretages gennem context.request.
        """

        if not self.is_ready():

            raise RuntimeError(
                "FASIT sessionheaders er ikke tilgængelige."
            )

        return self._headers.copy()

    def clear(self) -> None:
        """
        Fjerner registrerede autentificeringsheaders
        fra hukommelsen.
        """

        self._headers.clear()

        self._ready.clear()