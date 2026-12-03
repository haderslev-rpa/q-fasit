"""FASIT-test: læs eksisterende opgave som standard."""

import asyncio
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

from q_fasit.api.borger import (
    _find_matching_task,
    _walk,
    hent_borgeropgaver_metadata,
    opret_borgeropgave,
)
from q_fasit.api.client import FasitApiClient
from q_fasit.api.token_manager import FasitTokenManager

KUN_OPSLAG = False
CITIZEN_ID = "1f142495-3662-4202-ad02-575f4ef45b3f"  # Borgerens FASIT-UUID, ikke CPR.
EKSISTERENDE_TITEL = "TEST "
EKSISTERENDE_FORFALDSDATO = date(2026, 12, 2)
FORVENTET_STATUS = "Planlagt" #Hedder plannet ved API kaldet, men Planlagt ved GET api kaldet, derfor skal der stå Planlagt
FORVENTET_SAGSTYPE = "Kontanthjælp (uddannelsespålæg)"

# Bruges kun hvis KUN_OPSLAG = False.
TITEL = "Test"
KATEGORI_ID = "0946fe7a-d210-e411-ab9a-00155d000f16"
SAGS_ID = "d07fc03e-27c6-4d55-8597-27c9551ee08e"
SAGSBEHANDLER_ID = "1bd3dc1d-9d34-424d-7180-08dd70154d76"
TEAM_ID = "38cc93fb-3d33-48f9-86fd-05ad9abc1fbc"


async def main() -> None:
    if not CITIZEN_ID.strip():
        raise SystemExit("Udfyld CITIZEN_ID øverst i filen.")
    if not KUN_OPSLAG and not all((SAGS_ID, KATEGORI_ID, SAGSBEHANDLER_ID, TEAM_ID)):
        raise SystemExit("Udfyld de fire ID'er til oprettelse.")

    load_dotenv()  # Kun til den eksisterende ATS-loginopsætning.
    tokens = FasitTokenManager(credential_name="DIRXOPS", headless=True)
    klient = FasitApiClient(token_manager=tokens)
    try:
        if KUN_OPSLAG:
            metadata = await hent_borgeropgaver_metadata(klient, CITIZEN_ID)
            opgave = _find_matching_task(
                metadata,
                expected_title=EKSISTERENDE_TITEL,
                expected_due_date=EKSISTERENDE_FORFALDSDATO,
                expected_task_status=FORVENTET_STATUS,
                expected_case_type=FORVENTET_SAGSTYPE,
            )
            if opgave is None:
                felter = ("id", "title", "dueDate", "taskStatus", "caseType", "caseId")
                kandidater = [
                    {felt: post.get(felt) for felt in felter}
                    for post in _walk(metadata)
                    if isinstance(post, dict) and post.get("title") == EKSISTERENDE_TITEL
                ]
                print(json.dumps({"samme_titel": kandidater}, ensure_ascii=False, indent=2))
                raise SystemExit("Intet match. Ingen opgave er oprettet.")
        else:
            nu = datetime.now(ZoneInfo("Europe/Copenhagen"))
            opgave = await opret_borgeropgave(
                klient,
                citizen_id=CITIZEN_ID,
                case_id=SAGS_ID,
                category_id=KATEGORI_ID,
                responsible_case_worker_id=SAGSBEHANDLER_ID,
                responsible_team_id=TEAM_ID,
                titel=TITEL,
                forfaldsdato=nu.date(),
                case_type=FORVENTET_SAGSTYPE,
                task_status=FORVENTET_STATUS,
                bekraeft_foer_oprettelse=True,
            )
        print(json.dumps(opgave, ensure_ascii=False, indent=2, default=str))
    finally:
        try:
            await klient.close()
        finally:
            await tokens.close()


if __name__ == "__main__":
    asyncio.run(main())