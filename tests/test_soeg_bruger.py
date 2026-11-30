import asyncio
import json
import os
import sys
from contextlib import redirect_stdout

from dotenv import load_dotenv

from q_fasit.api.client import FasitApiClient
from q_fasit.api.brugere_og_organisationer import hent_bruger_via_id
from q_fasit.api.token_manager import FasitTokenManager

BRUGER_ID = "1bd3dc1d-9d34-424d-7180-08dd70154d76"  # Indsæt FASIT-brugerens UUID her.


async def main() -> None:
    if not BRUGER_ID.strip():
        raise SystemExit("Udfyld BRUGER_ID øverst i filen.")

    load_dotenv()
    token_manager = FasitTokenManager(
        credential_name=os.getenv("FASIT_CREDENTIAL_NAME", "DIRXOPS"),
        headless=os.getenv("FASIT_HEADLESS", "true").strip().lower() == "true",
    )
    api_client = FasitApiClient(token_manager=token_manager)

    # Send loginbeskeder til stderr, så stdout kun indeholder JSON.
    with redirect_stdout(sys.stderr):
        try:
            await token_manager.get_token()  # Starter FASIT og logger ind.
            resultat = await hent_bruger_via_id(api_client, BRUGER_ID)
        finally:
            try:
                await api_client.close()
            finally:
                await token_manager.close()

    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())