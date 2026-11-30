from typing import Any
from uuid import UUID

from q_fasit.api.client import FasitApiClient


HENT_BRUGER_ENDPOINT = "/api/organization/queries/getuserbyid"
SOEG_TEAMS_ENDPOINT = "/api/lookup/team/queries/getteamsbylookupquery"


def _som_uuid(vaerdi: object, feltnavn: str) -> str:
    """Validerer et FASIT-id og returnerer det som UUID-tekst."""
    if not isinstance(vaerdi, str) or not vaerdi.strip():
        raise ValueError(f"{feltnavn} skal være et UUID som tekst.")

    try:
        return str(UUID(vaerdi.strip()))
    except ValueError as fejl:
        raise ValueError(f"{feltnavn} er ikke et gyldigt UUID.") from fejl


async def hent_bruger_via_id(
    api_client: FasitApiClient,
    user_id: str,
) -> dict[str, Any]:
    """Henter brugerens id, team og status ud fra et kendt FASIT-bruger-id."""
    bruger_id = _som_uuid(user_id, "user_id")

    svar = await api_client.post(
        endpoint=HENT_BRUGER_ENDPOINT,
        json_body={"userId": bruger_id},
    )

    bruger = svar.get("user")
    if not isinstance(bruger, dict):
        raise RuntimeError("FASIT returnerede ikke en bruger i feltet 'user'.")

    try:
        returneret_id = _som_uuid(bruger.get("id"), "user.id")
        team_id = bruger.get("teamId")
        if team_id is not None:
            team_id = _som_uuid(team_id, "user.teamId")
    except ValueError as fejl:
        raise RuntimeError(f"Ugyldigt svar fra FASIT: {fejl}") from fejl

    if returneret_id != bruger_id:
        raise RuntimeError("FASIT returnerede et andet bruger-id end det søgte.")

    if not isinstance(bruger.get("isDisabled"), bool):
        raise RuntimeError("FASIT returnerede ikke en gyldig brugerstatus.")

    return {
        "id": returneret_id,
        "teamId": team_id,
        "teamName": bruger.get("teamName"),
        "isDisabled": bruger["isDisabled"],
    }


async def soeg_teams(
    api_client: FasitApiClient,
    query: str,
    *,
    medtag_inaktive: bool = False,
) -> list[dict[str, Any]]:
    """Returnerer de teams, der matcher søgeteksten. Intet match giver []."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query skal være en ikke-tom søgetekst.")
    if not isinstance(medtag_inaktive, bool):
        raise ValueError("medtag_inaktive skal være True eller False.")

    svar = await api_client.post(
        endpoint=SOEG_TEAMS_ENDPOINT,
        json_body={
            "query": query.strip(),
            "includeInactiveTeams": medtag_inaktive,
        },
    )

    teams = svar.get("teams")
    if not isinstance(teams, list):
        raise RuntimeError("FASIT returnerede ikke en liste i feltet 'teams'.")

    resultat = []
    for team in teams:
        if not isinstance(team, dict):
            raise RuntimeError("FASIT returnerede et team i et uventet format.")

        navn = team.get("displayName")
        deaktiveret = team.get("isDisabled")
        if not isinstance(navn, str) or not navn.strip():
            raise RuntimeError("Et team i FASIT-svaret mangler 'displayName'.")
        if not isinstance(deaktiveret, bool):
            raise RuntimeError("Et team i FASIT-svaret mangler gyldig status.")

        if deaktiveret and not medtag_inaktive:
            continue

        try:
            team_id = _som_uuid(team.get("id"), "team.id")
        except ValueError as fejl:
            raise RuntimeError(f"Ugyldigt svar fra FASIT: {fejl}") from fejl

        resultat.append({
            "id": team_id,
            "displayName": navn,
            "isDisabled": deaktiveret,
        })

    return resultat