"""Manuel integrationstest af et FASIT-journalnotat med to bilag.

Læg test.msg og Robot test.pdf i samme mappe som denne testfil.
Kør filen i VS Code med debuggeren. Ved stoppet før Udfør trykker
du F5 og skriver kun OPRET, hvis der skal gemmes et nyt testnotat.

Ved succes udskrives journal-id og de to bilag, der blev valideret
i formularen. Testen laver ikke et ekstra API-opslag efter gemning.
"""

import asyncio
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from q_fasit.functionality.journal_og_dokumenter_opret import nyt_journalnotat
from q_fasit.functionality.launch import launch_fasit
from q_haderslev_vbo.playwright.browser_session import BrowserSession


CITIZEN_ID = "1f142495-3662-4202-ad02-575f4ef45b3f"
CREDENTIAL_NAME = "DIRXOPS"

TITEL = "Test Underskrevet aktindsigt"
SAG = "Kontanthjælp (uddannelsespålæg) - 06-11-2026"
NOTATTYPE = "Modtaget post"
KILDE = "Ikke angivet"
NOTAT = "Se vedhæftede PDF-filer for detaljer."
OPRET_ADVIS = False
BEHOLD_BROWSER_VED_FEJL = True

TEST_MAPPE = Path(__file__).resolve().parent

FORVENTEDE_BILAG = {
    "test.msg": {
        "fasit_file_name": "test.pdf",
        "display_title": "Bilag - test",
        "converted_to_pdf": True,
    },
    "Robot test.pdf": {
        "fasit_file_name": "Robot test.pdf",
        "display_title": "Bilag - Robot test",
        "converted_to_pdf": False,
    },
}


async def vent_paa_enter_foer_browser_lukkes() -> None:
    """Holder browseren åben, så fejlen kan undersøges."""
    print("\nBrowseren bliver stående åben, så du kan undersøge fejlen.")
    try:
        await asyncio.to_thread(input, "Tryk Enter for at lukke browseren: ")
    except (EOFError, KeyboardInterrupt):
        print("\nInput blev afbrudt. Browseren lukkes nu.")


async def main() -> None:
    """Kontrollerer gemmekvitteringen og begge bilag i formularen."""
    if not CITIZEN_ID.strip():
        raise ValueError("Udfyld CITIZEN_ID med dit eksisterende testborger-id.")

    # documents er en liste af stier til originalfilerne.
    dokumenter = [TEST_MAPPE / filnavn for filnavn in FORVENTEDE_BILAG]
    for dokument in dokumenter:
        if not dokument.is_file():
            raise FileNotFoundError(f"Testfilen blev ikke fundet: {dokument}")

    session = BrowserSession(headless=False, debug=True, video=True)
    session_started = False
    page = None
    journal_id = None

    try:
        await session.start()
        session_started = True
        page = await session.new_page()

        print("1. Starter FASIT og logger ind...")
        await launch_fasit(
            page=page,
            session=session,
            credential_name=CREDENTIAL_NAME,
        )
        await session.screenshot(
            page,
            "01_fasit_launch_gennemfoert",
            always=True,
        )

        print("2. Vedhæfter testfilerne i denne rækkefølge:")
        for dokument in dokumenter:
            print(f"   {dokument.name}")

        now = datetime.now()
        result = await nyt_journalnotat(
            page=page,
            session=session,
            documents=dokumenter,
            titel=TITEL,
            sag=SAG,
            notattype=NOTATTYPE,
            kilde=KILDE,
            notat=NOTAT,
            haendelsesdato=now.strftime("%d-%m-%Y"),
            haendelsestidspunkt=now.strftime("%H:%M"),
            citizen_id=CITIZEN_ID,
            brevets_datering=None,
            opret_advis=OPRET_ADVIS,
            bekraeft_foer_oprettelse=True,
        )

        if "journal_id" not in result:
            raise AssertionError(
                "nyt_journalnotat() returnerede ikke feltet journal_id. "
                "Kontrollér, at testen importerer den nye version, "
                "og kontrollér journalen i FASIT før en ny kørsel."
            )

        journal_id = result["journal_id"]
        if not isinstance(journal_id, str) or not journal_id.strip():
            reason = result.get("reason") or "ukendt"
            raise AssertionError(
                f"Ingen brugbar gemmekvittering fra FASIT. Årsag: {reason}. "
                "Notatet kan være gemt. Kontrollér journalen før et nyt forsøg."
            )

        print(f"3. FASIT kvitterede med journal_id: {journal_id}")

        attachments = result.get("attachments")
        forventet_antal = len(FORVENTEDE_BILAG)
        if (
            result.get("attachment_count") != forventet_antal
            or not isinstance(attachments, list)
            or len(attachments) != forventet_antal
        ):
            raise AssertionError(
                f"Forventede præcis {forventet_antal} bilag valideret "
                "i journalformularen."
            )

        # Match på originalt filnavn, ikke på rækkefølgen i FASIT.
        bilag_pr_filnavn = {bilag["file_name"]: bilag for bilag in attachments}
        if bilag_pr_filnavn.keys() != FORVENTEDE_BILAG.keys():
            raise AssertionError(
                "Forkerte bilag i resultatet. "
                f"Forventede {list(FORVENTEDE_BILAG)}, "
                f"fik {list(bilag_pr_filnavn)}."
            )

        for filnavn, forventninger in FORVENTEDE_BILAG.items():
            bilag = bilag_pr_filnavn[filnavn]
            for felt, forventet in forventninger.items():
                faktisk = bilag.get(felt)
                if faktisk != forventet:
                    raise AssertionError(
                        f"{filnavn}: {felt} skulle være {forventet!r}, "
                        f"men var {faktisk!r}."
                    )

        print("Testen bestod. FASIT kvitterede, og begge bilag var i formularen:")
        for filnavn in FORVENTEDE_BILAG:
            bilag = bilag_pr_filnavn[filnavn]
            print(f"   {filnavn} → {bilag['fasit_file_name']}")

        # En fejl i screenshot må ikke få en bestået test til at fejle.
        if not page.is_closed():
            try:
                await session.screenshot(
                    page,
                    "02_nyt_journalnotat_med_to_bilag",
                    always=True,
                )
            except Exception as screenshot_error:
                print(f"Afsluttende screenshot kunne ikke gemmes: {screenshot_error}")

    except Exception as error:
        print(f"\nTesten fejlede: {type(error).__name__}: {error}")
        if isinstance(journal_id, str) and journal_id.strip():
            print(
                "FASIT har allerede kvitteret for notatet. "
                "Undersøg det eksisterende notat frem for at oprette igen."
            )

        if page is not None and not page.is_closed():
            try:
                await session.screenshot(
                    page,
                    "FEJL_nyt_journalnotat",
                    always=True,
                )
            except Exception as screenshot_error:
                print(f"Fejlscreenshot kunne ikke gemmes: {screenshot_error}")

            if BEHOLD_BROWSER_VED_FEJL:
                await vent_paa_enter_foer_browser_lukkes()

        raise

    finally:
        if session_started:
            print("Lukker browser-sessionen...")
            await session.close()


if __name__ == "__main__":
    asyncio.run(main())
