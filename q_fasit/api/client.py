import asyncio
import logging

from typing import Any

from q_fasit.api.session_manager import (
    FasitSessionManager,
)


logger = logging.getLogger(__name__)


class FasitApiClient:
    """
    Generel HTTP-klient til FASITs Jobcenter BFF.

    Klassen håndterer:

    - Sessionsbaseret autentificering
    - Cookies via Playwright
    - CSRF- og tenant-headers
    - GET-requests
    - POST-requests
    - Invalidering ved HTTP 401
    - Automatisk genforsøg af GET ved HTTP 401

    Klienten indeholder ikke borgerspecifik
    eller sagspecifik logik.
    """

    BASE_URL = "https://jobcenter-bff.schultzfasit.dk"

    TIMEOUT_MS = 30_000

    def __init__(
        self,
        session_manager: FasitSessionManager,
    ) -> None:
        """
        Opretter en generel FASIT API-klient.
        """

        self._session_manager = session_manager
        self._closed = False
        self._request_lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # GENEREL HTTP-REQUEST
    # ------------------------------------------------------------------

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        if not endpoint.startswith("/api/"):
            raise ValueError(
                "Endpoint skal starte med /api/."
            )

        if "\\" in endpoint or "#" in endpoint:
            raise ValueError(
                "Endpoint indeholder ugyldige tegn."
            )

        method = method.upper()

        if method not in {"GET", "POST"}:
            raise ValueError(
                f"HTTP-metoden {method} understøttes ikke."
            )

        url = f"{self.BASE_URL}{endpoint}"

        # GET må forsøges igen ved HTTP 401.
        # POST må ikke automatisk gentages.

        max_attempts = 2 if method == "GET" else 1

        async with self._request_lock:

            if self._closed:
                raise RuntimeError(
                    "FASIT API-klienten er lukket."
                )

            for attempt in range(max_attempts):

                request_context, headers = (
                    await self._session_manager.get_session()
                )

                logger.info(
                    "Sender FASIT API-kald: %s",
                    method,
                )

                request_kwargs: dict[str, Any] = {
                    "method": method,
                    "headers": headers,
                    "timeout": self.TIMEOUT_MS,
                    "max_redirects": 0,
                    "max_retries": 0,
                }

                if params is not None:
                    request_kwargs["params"] = params

                if json_body is not None:
                    request_kwargs["data"] = json_body

                response = await request_context.fetch(
                    url,
                    **request_kwargs,
                )

                try:

                    status = response.status

                    logger.info(
                        "FASIT returnerede HTTP %s.",
                        status,
                    )

                    # ----------------------------------------------
                    # HTTP 401: SESSION IKKE AUTENTIFICERET
                    # ----------------------------------------------

                    if status == 401:

                        self._session_manager.invalidate_session()

                        if attempt + 1 < max_attempts:

                            logger.warning(
                                "FASIT-session afvist. "
                                "Fornyer sessionen og "
                                "gentager GET-kald."
                            )

                            continue

                        raise RuntimeError(
                            "FASIT API returnerede HTTP 401. "
                            "Sessionen er invalideret."
                        )

                    # ----------------------------------------------
                    # HTTP 403: ADGANG AFVIST
                    # ----------------------------------------------

                    if status == 403:

                        raise RuntimeError(
                            "FASIT API returnerede HTTP 403. "
                            "Kontroller adgangsrettigheder, "
                            "CSRF og tenant."
                        )

                    # ----------------------------------------------
                    # VIDERESTILLING
                    # ----------------------------------------------

                    if 300 <= status < 400:

                        self._session_manager.invalidate_session()

                        raise RuntimeError(
                            f"FASIT API returnerede HTTP {status} "
                            "med en uventet viderestilling."
                        )

                    # ----------------------------------------------
                    # ØVRIGE HTTP-FEJL
                    # ----------------------------------------------

                    if not response.ok:

                        raise RuntimeError(
                            "FASIT API-kald fejlede. "
                            f"HTTP-status: {status}."
                        )

                    # ----------------------------------------------
                    # TOMT RESPONSE
                    # ----------------------------------------------

                    if status == 204:

                        return {}

                    # ----------------------------------------------
                    # JSON-RESPONSE
                    # ----------------------------------------------

                    try:

                        response_body = await response.json()

                    except ValueError as error:

                        raise RuntimeError(
                            "FASIT returnerede ikke "
                            "et gyldigt JSON-response."
                        ) from error

                    if not isinstance(
                        response_body,
                        dict,
                    ):

                        raise RuntimeError(
                            "FASIT returnerede et "
                            "uventet JSON-format. "
                            "Forventede en dictionary, "
                            f"men modtog "
                            f"{type(response_body).__name__}."
                        )

                    return response_body

                finally:

                    await response.dispose()

        raise RuntimeError(
            "FASIT API-kald kunne ikke gennemføres."
        )

    # ------------------------------------------------------------------
    # GET
    # ------------------------------------------------------------------

    async def get(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Sender en GET-request til FASIT.

        Output:
            FASITs JSON-response som dictionary.
        """

        return await self._request(
            method="GET",
            endpoint=endpoint,
            params=params,
        )

    # ------------------------------------------------------------------
    # POST
    # ------------------------------------------------------------------

    async def post(
        self,
        endpoint: str,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Sender en POST-request til FASIT.

        POST-kald gentages ikke automatisk.

        Output:
            FASITs JSON-response som dictionary.
        """

        return await self._request(
            method="POST",
            endpoint=endpoint,
            json_body=json_body,
        )

    # ------------------------------------------------------------------
    # CLOSE
    # ------------------------------------------------------------------

    async def close(self) -> None:
        """
        Lukker API-klienten.

        Session-manageren lukkes ikke her,
        da den kan være delt med andre klienter.
        """

        async with self._request_lock:

            self._closed = True