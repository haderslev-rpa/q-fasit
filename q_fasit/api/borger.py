from datetime import date, datetime, time
import json
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from q_fasit.api.client import FasitApiClient
from q_fasit.utils import normalize_cpr
import asyncio
from datetime import date, datetime
from typing import Any, Iterator


# ---------------------------------------------------------------------------
# Borgeropslag og borgerdata
# ---------------------------------------------------------------------------

BORGER_SEARCH_ENDPOINT = (
    "/api/search/queries/rankedsearchquery"
)

BORGER_DFDG_ENDPOINT = (
    "/api/search/queries/getcitizenfromdfdg"
)

OPRET_BORGER_ENDPOINT = (
    "/api/search/commands/createcitizen"
)

BORGER_INFORMATION_ENDPOINT = (
    "/api/citizen/queries/"
    "getauthoritycitizencontext"
)


OPRET_BORGEROPGAVE_ENDPOINT = (
    "/api/citizen/citizentask/commands/"
    "createcitizentask"
)

BORGER_ADRESSEHISTORIK_ENDPOINT = (
    "/api/citizen/citizenmasterdata/citizencore/queries/"
    "getcitizenaddresshistory"
)

BORGEROVERBLIK_BESKAEFTIGELSE_ENDPOINT = (
    "/api/citizen/citizenoverview/queries/"
    "getcitizenoverviewdataforbeskaeftigelse"
)

CITIZEN_TASKS_METADATA_ENDPOINT = (
    "/api/citizen/citizentask/queries/"
    "getcitizentasksmetadata"
)

DANISH_TIME_ZONE = ZoneInfo(
    "Europe/Copenhagen"
)

JOURNAL_OG_DOKUMENTER_ENDPOINT = (
    "/api/citizen/journal/queries/"
    "getjournalnotesforcitizenid"
)

FORSOERGELSES_HISTORIK_ENDPOINT = (
    "/api/citizen/citizenmasterdata/"
    "sustenancehistory/queries/"
    "getsustenancehistoryyear"
)

SAGER_ENDPOINT = (
    "/api/citizen/case/queries/getcases"
)


# ---------------------------------------------------------------------------
# Forskellige udtræk
# ---------------------------------------------------------------------------

LISTE_SEARCH_ENDPOINT = (
    "/api/search"
)

LISTE_OPLYSNINGSSKEMAER = (
    "LISTE_OPLYSNINGSSKEMAER"
)

OPLYSNINGSSKEMA_TARGET_GROUP_ID = (
    "aa5c6a8e-1b27-e111-9ada-005056a823a6"
)

# ---------------------------------------------------------------------------
# Aktivitetsparate kontanthjælpsmodtagere over 30 - afklaringsretten.
# ---------------------------------------------------------------------------

AKTIVITETSPARATE_KONTANTHJAELPSMODTAGERE_OVER_30 = (
    "AKTIVITETSPARATE_KONTANTHJAELPSMODTAGERE_OVER_30"
)

AKTIVITETSPARATE_TARGET_GROUP_ID = (
    "a65c6a8e-1b27-e111-9ada-005056a823a6"
)


# ---------------------------------------------------------------------------
# Persongrupper
# ---------------------------------------------------------------------------

PERSONGRUPPE_ENDPOINT = (
    "/api/citizen/citizenmasterdata/persongroup/queries/"
    "getpersongroups"
)

PERSONGRUPPEMARKERINGER_ENDPOINT = (
    "/api/citizen/citizenmasterdata/persongroup/queries/"
    "getpersongroupmarkingsforcitizen"
)

OPRET_PERSONGRUPPEMARKERING_ENDPOINT = (
    "/api/citizen/citizenmasterdata/persongroup/queries/"
    "createpersongroupmarking"
)


# ---------------------------------------------------------------------------
# Kommunens markeringer
# ---------------------------------------------------------------------------

KOMMUNENS_MARKERINGER_NOTER_ENDPOINT = (
    "/api/citizen/citizenmasterdata/citizencore/queries/"
    "getnotesforcitizen"
)

OPDATER_KOMMUNENS_MARKERINGER_ENDPOINT = (
    "/api/citizen/citizenmasterdata/citizencore/commands/"
    "updatenotes"
)


# ---------------------------------------------------------------------------
# Typer
# ---------------------------------------------------------------------------

DatoType = str | date | datetime


# ---------------------------------------------------------------------------
# Generelle hjælpefunktioner
# ---------------------------------------------------------------------------

def _validate_citizen_id(
    citizen_id: str,
) -> str:
    """
    Validerer og normaliserer et citizenId.

    Parametre:
    - citizen_id: Borgerens FASIT-id.

    Output:
    Et citizenId i standardiseret UUID-format.

    Funktionen kaster ValueError, hvis værdien:
    - ikke er tekst,
    - er tom,
    - ikke har et gyldigt UUID-format.
    """
    if not isinstance(citizen_id, str):
        raise ValueError(
            "citizen_id skal være en tekstværdi."
        )

    normalized_citizen_id = citizen_id.strip()

    if not normalized_citizen_id:
        raise ValueError(
            "citizen_id må ikke være tom."
        )

    try:
        parsed_citizen_id = UUID(
            normalized_citizen_id
        )
    except ValueError as error:
        raise ValueError(
            "citizen_id havde ikke et gyldigt "
            "UUID-format."
        ) from error

    return str(parsed_citizen_id)

def _validate_uuid(
    value: str,
    field_name: str,
) -> str:
    """Validerer og normaliserer et UUID-felt.

    Parametre:
    - value: UUID-værdien som tekst.
    - field_name: Feltnavnet til eventuelle fejlbeskeder.

    Output:
    UUID-værdien i standardiseret format.
    """
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} skal være en tekstværdi."
        )

    normalized_value = value.strip()

    if not normalized_value:
        raise ValueError(
            f"{field_name} må ikke være tom."
        )

    try:
        parsed_value = UUID(
            normalized_value
        )

    except ValueError as error:
        raise ValueError(
            f"{field_name} havde ikke et gyldigt "
            "UUID-format."
        ) from error

    return str(
        parsed_value
    )


def _cpr_uden_bindestreg(
    cpr: str,
) -> str:
    """
    Validerer CPR-nummeret og returnerer det
    som 10 sammenhængende cifre.

    Eksempel:
    111111-1111 bliver til 1111111111.
    """
    normalized_cpr = normalize_cpr(
        cpr
    )

    cpr_uden_bindestreg = (
        normalized_cpr.replace(
            "-",
            "",
        )
    )

    if (
        len(cpr_uden_bindestreg) != 10
        or not cpr_uden_bindestreg.isdigit()
    ):
        raise ValueError(
            "CPR-nummeret kunne ikke normaliseres "
            "til 10 cifre."
        )

    return cpr_uden_bindestreg


def _validate_target_group_id(
    target_group_id: str,
) -> str:
    """
    Validerer og normaliserer et target group-id.

    Output:
    Target group-id'et i standardiseret UUID-format.
    """
    if not isinstance(target_group_id, str):
        raise ValueError(
            "target_group_id skal være en tekstværdi."
        )

    normalized_target_group_id = (
        target_group_id.strip()
    )

    if not normalized_target_group_id:
        raise ValueError(
            "target_group_id må ikke være tom."
        )

    try:
        parsed_target_group_id = UUID(
            normalized_target_group_id
        )
    except ValueError as error:
        raise ValueError(
            "target_group_id havde ikke et "
            "gyldigt UUID-format."
        ) from error

    return str(parsed_target_group_id)


def _validate_response(
    result: Any,
    response_name: str,
) -> dict[str, Any]:
    """
    Kontrollerer, at et API-response er en dictionary.

    Parametre:
    - result: API-responsen, som skal valideres.
    - response_name: Navnet på API-kaldet til fejlbeskeden.

    Output:
    Det validerede API-response.
    """
    if not isinstance(result, dict):
        raise RuntimeError(
            f"{response_name} havde et uventet "
            "responseformat. Forventede en dictionary, "
            f"men modtog {type(result).__name__}."
        )

    return result

def _walk(
    value: Any,
) -> Iterator[Any]:
    """Gennemløber dictionaries og lister rekursivt."""
    yield value

    if isinstance(value, dict):
        for child in value.values():
            yield from _walk(child)

    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)

def _normalize_text(
    value: str,
) -> str:
    """Normaliserer tekst til sammenligning."""
    return " ".join(
        value.split()
    ).casefold()


def _parse_task_due_date(
    value: Any,
) -> date | None:
    """Konverterer FASITs forfaldsdato til dansk kalenderdato."""
    if value in (None, ""):
        return None

    if isinstance(value, datetime):
        parsed_value = value

    elif isinstance(value, date):
        return value

    elif isinstance(value, str):
        try:
            parsed_value = datetime.fromisoformat(
                value.strip().replace(
                    "Z",
                    "+00:00",
                )
            )

        except ValueError:
            return None

    else:
        return None

    if parsed_value.tzinfo is not None:
        parsed_value = parsed_value.astimezone(
            DANISH_TIME_ZONE
        )

    return parsed_value.date()


def _parse_expected_due_date(
    value: date | datetime | str,
) -> date:
    """Konverterer den forventede forfaldsdato til en dato."""
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(
                DANISH_TIME_ZONE
            )

        return value.date()

    if isinstance(value, date):
        return value

    if not isinstance(value, str):
        raise ValueError(
            "forventet_forfaldsdato skal være date, "
            "datetime eller tekst."
        )

    normalized_value = value.strip()

    if not normalized_value:
        raise ValueError(
            "forventet_forfaldsdato må ikke være tom."
        )

    try:
        parsed_datetime = datetime.fromisoformat(
            normalized_value.replace(
                "Z",
                "+00:00",
            )
        )

        if parsed_datetime.tzinfo is not None:
            parsed_datetime = parsed_datetime.astimezone(
                DANISH_TIME_ZONE
            )

        return parsed_datetime.date()

    except ValueError:
        pass

    for date_format in (
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(
                normalized_value,
                date_format,
            ).date()

        except ValueError:
            continue

    raise ValueError(
        "forventet_forfaldsdato havde ikke et "
        "understøttet datoformat."
    )


def _find_matching_task(
    tasks_result: dict[str, Any],
    *,
    expected_title: str,
    expected_due_date: date,
    expected_task_status: str,
    expected_case_type: str,
) -> dict[str, Any] | None:
    """Finder en opgave med de forventede værdier."""
    normalized_title = _normalize_text(
        expected_title
    )
    normalized_status = _normalize_text(
        expected_task_status
    )
    normalized_case_type = _normalize_text(
        expected_case_type
    )

    for value in _walk(
        tasks_result
    ):
        if not isinstance(value, dict):
            continue

        title = value.get(
            "title"
        )
        task_status = value.get(
            "taskStatus"
        )
        case_type = value.get(
            "caseType"
        )
        due_date = _parse_task_due_date(
            value.get("dueDate")
        )

        if (
            not isinstance(title, str)
            or not isinstance(task_status, str)
            or not isinstance(case_type, str)
            or due_date is None
        ):
            continue

        title_matches = (
            _normalize_text(title)
            == normalized_title
        )
        due_date_matches = (
            due_date
            == expected_due_date
        )
        status_matches = (
            _normalize_text(task_status)
            == normalized_status
        )
        case_type_matches = (
            _normalize_text(case_type)
            == normalized_case_type
        )

        if (
            title_matches
            and due_date_matches
            and status_matches
            and case_type_matches
        ):
            return value

    return None



# ---------------------------------------------------------------------------
# Hjælpefunktioner til oplysningsskemaer
# ---------------------------------------------------------------------------

def _find_search_result_list(
    value: Any,
) -> list[Any] | None:
    """
    Finder den relevante resultatliste rekursivt
    i FASITs searchResult.

    Tomme lister ignoreres først, fordi searchResult
    kan indeholde tomme metadata- og filterlister.
    """
    if isinstance(value, list):
        if value:
            return value

        return None

    if not isinstance(value, dict):
        return None

    preferred_keys = (
        "rows",
        "results",
        "items",
        "documents",
        "records",
        "hits",
        "cases",
        "data",
        "values",
        "searchResults",
        "result",
    )

    for key in preferred_keys:
        candidate = value.get(key)

        if (
            isinstance(candidate, list)
            and candidate
        ):
            return candidate

    for key in preferred_keys:
        candidate = value.get(key)

        if isinstance(candidate, dict):
            nested_result = _find_search_result_list(
                candidate
            )

            if nested_result is not None:
                return nested_result

    largest_list: list[Any] | None = None

    for candidate in value.values():
        if isinstance(candidate, list):
            if (
                candidate
                and (
                    largest_list is None
                    or len(candidate) > len(largest_list)
                )
            ):
                largest_list = candidate

        elif isinstance(candidate, dict):
            nested_result = _find_search_result_list(
                candidate
            )

            if (
                nested_result is not None
                and (
                    largest_list is None
                    or len(nested_result)
                    > len(largest_list)
                )
            ):
                largest_list = nested_result

    return largest_list


def _find_search_total(
    value: Any,
) -> int | None:
    """
    Finder FASITs oplyste samlede antal rekursivt.
    """
    if not isinstance(value, dict):
        return None

    total_keys = (
        "totalHits",
        "totalCount",
        "totalResults",
        "numberOfResults",
        "totalNumberOfResults",
        "rowCount",
        "recordCount",
        "hitsCount",
    )

    for key in total_keys:
        candidate = value.get(key)

        if (
            isinstance(candidate, int)
            and not isinstance(candidate, bool)
            and candidate >= 0
        ):
            return candidate

    for candidate in value.values():
        if isinstance(candidate, dict):
            nested_total = _find_search_total(
                candidate
            )

            if nested_total is not None:
                return nested_total

    return None


def _create_oplysningsskema_payload(
    *,
    created_after: str,
    target_group_id: str,
    case_statuses: list[str],
    page_number: int,
    page_size: int,
) -> dict[str, Any]:
    """
    Opretter den dokumenterede payload til
    listen over oplysningsskemaer.
    """
    return {
        "body": {
            "universe": "citizen",
            "usePreviewVersion": False,
            "queryType": "fasitDsl",
            "query": {
                "condition": "and",
                "rules": [
                    {
                        "rules": [
                            {
                                "field": (
                                    "Cases.CaseStatus"
                                ),
                                "operator": "in",
                                "value": case_statuses,
                            },
                            {
                                "field": (
                                    "Cases.TargetGroup"
                                ),
                                "operator": "eq",
                                "value": [
                                    target_group_id
                                ],
                            },
                            {
                                "field": (
                                    "Cases.CreatedOn"
                                ),
                                "operator": "gt",
                                "value": created_after,
                            },
                        ],
                        "condition": "and",
                        "cardinality": "any",
                        "type": "Cases",
                    }
                ],
            },
            "dslVersion": "1.0.0",
            "resultType": "Cases",
            "columns": [
                {
                    "name": "CitizenCprFormatted",
                },
                {
                    "name": "Cases.CreatedOn",
                },
            ],
            "sortColumns": [
                {
                    "desc": False,
                    "name": "CitizenFullName",
                }
            ],
            "columnFilters": [],
            "embeddedSortColumns": [],
        },
        "pageNumber": page_number,
        "pageSize": page_size,
        "embeddedPageNumber": 0,
        "embeddedPageSize": 100,
    }

def _create_aktivitetsparate_over_30_payload(
    *,
    target_group_id: str,
    primary_case_statuses: list[str],
    page_number: int,
    page_size: int,
) -> dict[str, Any]:
    """
    Opretter payloaden til listen over aktivitetsparate
    kontanthjælpsmodtagere over 30 år.

    Søgekriterier:
    - Primær sagsstatus skal være 1 eller 3.
    - Borgeren skal have en sag i den angivne målgruppe.
    - Sagen skal være aktiv på dags dato eller uden slutdato.
    - Borgerens alder skal være over 29 år.
    """
    return {
        "body": {
            "universe": "citizen",
            "usePreviewVersion": False,
            "queryType": "fasitDsl",
            "query": {
                "condition": "and",
                "rules": [
                    {
                        "value": primary_case_statuses,
                        "field": (
                            "PrimaryCase."
                            "PrimaryCaseStatus"
                        ),
                        "operator": "in",
                    },
                    {
                        "rules": [
                            {
                                "field": (
                                    "Cases.TargetGroup"
                                ),
                                "operator": "eq",
                                "value": [
                                    target_group_id,
                                ],
                            },
                            {
                                "rules": [
                                    {
                                        "field": (
                                            "Cases.CaseEndDate"
                                        ),
                                        "operator": "ge",
                                        "value": "@dd",
                                    },
                                    {
                                        "field": (
                                            "Cases.CaseEndDate"
                                        ),
                                        "operator": "empty",
                                    },
                                ],
                                "condition": "or",
                            },
                        ],
                        "condition": "and",
                        "cardinality": "any",
                        "type": "Cases",
                    },
                    {
                        "field": "CitizenAge",
                        "operator": "gt",
                        "value": "29",
                    },
                ],
            },
            "dslVersion": "1.0.0",
            "columns": [
                {
                    "name": "CitizenFullName",
                },
                {
                    "name": "CitizenCprFormatted",
                },
                {
                    "name": (
                        "PrimaryCase."
                        "CitizenCurrentTargetGroup"
                    ),
                },
                {
                    "name": (
                        "PrimaryCase."
                        "PrimaryCaseStartDate"
                    ),
                },
                {
                    "name": (
                        "PrimaryCase."
                        "PrimaryCaseEndDate"
                    ),
                },
                {
                    "name": "CitizenAge",
                },
            ],
            "sortColumns": [
                {
                    "desc": False,
                    "name": "CitizenFullName",
                },
            ],
            "columnFilters": [],
            "embeddedSortColumns": [],
        },
        "pageNumber": page_number,
        "pageSize": page_size,
        "embeddedPageNumber": 0,
        "embeddedPageSize": 100,
    }

# ---------------------------------------------------------------------------
# Hjælpefunktioner til persongrupper
# ---------------------------------------------------------------------------

def _normaliser_persongruppenavn(
    navn: str,
) -> str:
    """
    Normaliserer et persongruppenavn til sammenligning.
    """
    if not isinstance(navn, str):
        raise ValueError(
            "persongruppenavn skal være en tekstværdi."
        )

    normaliseret_navn = " ".join(
        navn.split()
    ).casefold()

    if not normaliseret_navn:
        raise ValueError(
            "persongruppenavn må ikke være tomt."
        )

    return normaliseret_navn


def _parse_dansk_dato(
    dato: DatoType,
    feltnavn: str,
) -> date:
    """
    Konverterer en dato til et date-objekt.

    Understøttede tekstformater:
    - dd/mm/yyyy
    - dd-mm-yyyy
    - yyyy-mm-dd
    """
    if isinstance(dato, datetime):
        return dato.date()

    if isinstance(dato, date):
        return dato

    if not isinstance(dato, str):
        raise ValueError(
            f"{feltnavn} skal være tekst, date "
            "eller datetime."
        )

    normaliseret_dato = dato.strip()

    if not normaliseret_dato:
        raise ValueError(
            f"{feltnavn} må ikke være tom."
        )

    datoformater = (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
    )

    for datoformat in datoformater:
        try:
            return datetime.strptime(
                normaliseret_dato,
                datoformat,
            ).date()
        except ValueError:
            continue

    raise ValueError(
        f"{feltnavn} havde et ugyldigt datoformat. "
        "Brug dd/mm/yyyy, dd-mm-yyyy eller yyyy-mm-dd."
    )


def _dato_til_fasit_utc(
    dato: DatoType,
    feltnavn: str,
) -> str:
    """
    Konverterer dansk lokal midnat til UTC-formatet,
    som FASIT anvender.

    Eksempel:
    04/09/2026 bliver 2026-09-03T22:00:00.000Z,
    fordi Danmark er UTC+2 den 4. september 2026.
    """
    parsed_dato = _parse_dansk_dato(
        dato=dato,
        feltnavn=feltnavn,
    )

    dansk_tidszone = ZoneInfo(
        "Europe/Copenhagen"
    )

    lokal_midnat = datetime.combine(
        parsed_dato,
        time.min,
        tzinfo=dansk_tidszone,
    )

    utc_tidspunkt = lokal_midnat.astimezone(
        ZoneInfo("UTC")
    )

    return (
        utc_tidspunkt.strftime(
            "%Y-%m-%dT%H:%M:%S"
        )
        + ".000Z"
    )


def _find_person_group_id(
    person_groups: list[Any],
    persongruppenavn: str,
) -> str:
    """
    Finder et aktivt personGroupId ud fra navnet.

    Navnet sammenlignes uden forskel på store og små
    bogstaver og med normaliserede mellemrum.
    """
    soegt_navn = _normaliser_persongruppenavn(
        persongruppenavn
    )

    navnematches: list[dict[str, Any]] = []

    for person_group in person_groups:
        if not isinstance(person_group, dict):
            continue

        navn = person_group.get(
            "name"
        )

        if not isinstance(navn, str):
            continue

        if (
            _normaliser_persongruppenavn(navn)
            == soegt_navn
        ):
            navnematches.append(
                person_group
            )

    if not navnematches:
        raise RuntimeError(
            "Der blev ikke fundet en persongruppe "
            f"med navnet '{persongruppenavn}'."
        )

    aktive_matches = [
        person_group
        for person_group in navnematches
        if person_group.get("isActive") is True
    ]

    if not aktive_matches:
        raise RuntimeError(
            "Persongruppen blev fundet, men ingen "
            "matchende persongruppe er aktiv. "
            f"Navn: '{persongruppenavn}'."
        )

    if len(aktive_matches) > 1:
        raise RuntimeError(
            "Der blev fundet flere aktive "
            "persongrupper med samme navn. "
            f"Navn: '{persongruppenavn}'."
        )

    person_group_id = aktive_matches[0].get(
        "id"
    )

    if (
        not isinstance(person_group_id, str)
        or not person_group_id.strip()
    ):
        raise RuntimeError(
            "Persongruppen blev fundet, men "
            "resultatet manglede feltet 'id'."
        )

    try:
        return str(
            UUID(person_group_id.strip())
        )
    except ValueError as error:
        raise RuntimeError(
            "Persongruppens id havde ikke et "
            "gyldigt UUID-format."
        ) from error


# ---------------------------------------------------------------------------
# Borgeropslag
# ---------------------------------------------------------------------------

async def search_citizen(
    api_client: FasitApiClient,
    cpr: str,
) -> dict[str, Any]:
    """
    Søger efter en borger i FASIT via CPR-nummer.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - cpr: CPR-nummer med eller uden bindestreg.

    Output:
    Hele FASITs søgeresultat som en dictionary.
    """
    normalized_cpr = normalize_cpr(cpr)

    payload = {
        "universe": "citizen",
        "queryString": normalized_cpr,
        "documentTypes": ["citizen"],
        "page": 0,
        "selectedFilters": [],
    }

    result = await api_client.post(
        endpoint=BORGER_SEARCH_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="BORGER_SEARCH",
    )

def _find_citizen_id_i_search_result(
    search_result: dict[str, Any],
    cpr: str,
) -> str | None:
    """
    Finder borgerens documentId i et normalt
    FASIT-søgeresultat.

    Kun resultatet, hvor det søgte CPR-nummer fremgår
    præcist i titlen, accepteres. Resultater, hvor CPR
    kun forekommer i beskrivelsen eller noter, ignoreres.

    Output:
    - citizenId som tekst, hvis borgeren blev fundet.
    - None, hvis ingen borger blev fundet.

    Funktionen kaster RuntimeError, hvis flere borgere
    har det søgte CPR-nummer i titlen, eller hvis det
    matchende resultat mangler documentId.
    """
    normalized_cpr = normalize_cpr(
        cpr
    )

    ranked_results = search_result.get(
        "rankedSearchResult",
        [],
    )

    if not isinstance(ranked_results, list):
        raise RuntimeError(
            "FASITs rankedSearchResult havde et "
            "uventet format."
        )

    expected_cpr_text = (
        f"({normalized_cpr})"
    )

    citizen_results = [
        result
        for result in ranked_results
        if (
            isinstance(result, dict)
            and result.get("documentType") == "citizen"
            and isinstance(result.get("title"), str)
            and expected_cpr_text in result["title"]
        )
    ]

    if not citizen_results:
        return None

    if len(citizen_results) > 1:
        raise RuntimeError(
            "FASIT returnerede flere borgere, hvor "
            "CPR-nummeret matchede titlen præcist."
        )

    citizen_id = citizen_results[0].get(
        "documentId"
    )

    if (
        not isinstance(citizen_id, str)
        or not citizen_id.strip()
    ):
        raise RuntimeError(
            "Borgeren blev fundet, men resultatet "
            "manglede documentId."
        )

    return _validate_citizen_id(
        citizen_id
    )

async def hent_borger_id(
    api_client: FasitApiClient,
    cpr: str,
    *,
    opret_borger_hvis_ikke_findes: bool = False,
) -> str:
    """
    Søger efter en borger og returnerer borgerens citizenId.

    Hvis borgeren ikke findes i FASIT, kan funktionen
    valgfrit forsøge at:

    1. Hente borgeren fra DFDG.
    2. Oprette borgeren i FASIT.
    3. Søge efter borgeren igen i FASIT.
    4. Returnere citizenId fra den normale søgning.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - cpr: CPR-nummer med eller uden bindestreg.
    - opret_borger_hvis_ikke_findes:
      - False: Borgeren oprettes ikke.
      - True: Borgeren forsøges hentet fra DFDG og
        oprettet i FASIT.

    Standard:
    opret_borger_hvis_ikke_findes er False.

    Output:
    Borgerens FASIT-id som tekst.
    """
    if not isinstance(
        opret_borger_hvis_ikke_findes,
        bool,
    ):
        raise ValueError(
            "opret_borger_hvis_ikke_findes skal "
            "være True eller False."
        )

    normalized_cpr = normalize_cpr(
        cpr
    )

    search_result = await search_citizen(
        api_client=api_client,
        cpr=normalized_cpr,
    )

    existing_citizen_id = (
        _find_citizen_id_i_search_result(
            search_result=search_result,
            cpr=normalized_cpr,
        )
    )

    if existing_citizen_id is not None:
        return existing_citizen_id

    if not opret_borger_hvis_ikke_findes:
        raise RuntimeError(
            "Der blev ikke fundet en borger med det "
            "angivne CPR-nummer."
        )

    created_citizen_id = await opret_borger_fra_dfdg(
        api_client=api_client,
        cpr=normalized_cpr,
    )

    search_result_after_creation = (
        await search_citizen(
            api_client=api_client,
            cpr=normalized_cpr,
        )
    )

    searched_citizen_id = (
        _find_citizen_id_i_search_result(
            search_result=search_result_after_creation,
            cpr=normalized_cpr,
        )
    )

    if searched_citizen_id is None:
        raise RuntimeError(
            "Borgeren blev oprettet i FASIT, men "
            "kunne ikke findes i den efterfølgende "
            "normale søgning."
        )

    if searched_citizen_id != created_citizen_id:
        raise RuntimeError(
            "CitizenId fra oprettelsen matcher ikke "
            "documentId fra den efterfølgende søgning."
        )

    return searched_citizen_id


async def hent_borger_fra_dfdg(
    api_client: FasitApiClient,
    cpr: str,
) -> dict[str, Any]:
    """
    Henter en borger fra DFDG, når borgeren endnu
    ikke findes i FASIT.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - cpr: CPR-nummer med eller uden bindestreg.

    Output:
    DFDG-borgeren som en dictionary.

    Eksempel:
    {
        "title": "...",
        "description": "...",
        "documentId": "1111111111",
        "documentType": "DfdgCitizen"
    }
    """
    normalized_cpr = _cpr_uden_bindestreg(
        cpr
    )

    payload = {
        "citizenCpr": normalized_cpr,
    }

    result = await api_client.post(
        endpoint=BORGER_DFDG_ENDPOINT,
        json_body=payload,
    )

    result = _validate_response(
        result=result,
        response_name="BORGER_FRA_DFDG",
    )

    citizens = result.get(
        "citizen"
    )

    if not isinstance(citizens, list):
        raise RuntimeError(
            "DFDG-responsen manglede en liste "
            "i feltet 'citizen'."
        )

    if not citizens:
        raise RuntimeError(
            "Borgeren blev ikke fundet i DFDG."
        )

    if len(citizens) > 1:
        raise RuntimeError(
            "DFDG returnerede flere borgere for "
            "det angivne CPR-nummer."
        )

    dfdg_citizen = citizens[0]

    if not isinstance(dfdg_citizen, dict):
        raise RuntimeError(
            "DFDG returnerede borgeren i et "
            "uventet format."
        )

    document_type = dfdg_citizen.get(
        "documentType"
    )

    if document_type != "DfdgCitizen":
        raise RuntimeError(
            "DFDG-resultatet havde en uventet "
            "documentType. "
            f"Modtog {document_type!r}."
        )

    document_id = dfdg_citizen.get(
        "documentId"
    )

    if not isinstance(document_id, str):
        raise RuntimeError(
            "DFDG-resultatet manglede en tekstværdi "
            "i feltet 'documentId'."
        )

    normalized_document_id = (
        document_id
        .replace("-", "")
        .strip()
    )

    if normalized_document_id != normalized_cpr:
        raise RuntimeError(
            "CPR-nummeret i DFDG-resultatet matcher "
            "ikke det CPR-nummer, der blev søgt efter."
        )

    return dfdg_citizen

async def opret_borger_fra_dfdg(
    api_client: FasitApiClient,
    cpr: str,
) -> str:
    """
    Opretter en DFDG-borger i FASIT.

    Funktionen kontrollerer først, at borgeren findes
    i DFDG. Derefter oprettes borgeren i FASIT.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - cpr: CPR-nummer med eller uden bindestreg.

    Output:
    Det citizenId, som FASIT returnerer efter oprettelsen.
    """
    normalized_cpr = _cpr_uden_bindestreg(
        cpr
    )

    dfdg_citizen = await hent_borger_fra_dfdg(
        api_client=api_client,
        cpr=normalized_cpr,
    )

    document_id = dfdg_citizen.get(
        "documentId"
    )

    if not isinstance(document_id, str):
        raise RuntimeError(
            "DFDG-resultatet manglede documentId."
        )

    normalized_document_id = (
        document_id
        .replace("-", "")
        .strip()
    )

    if normalized_document_id != normalized_cpr:
        raise RuntimeError(
            "DFDG-borgerens documentId matcher "
            "ikke det angivne CPR-nummer."
        )

    payload = {
        "cpr": normalized_cpr,
    }

    result = await api_client.post(
        endpoint=OPRET_BORGER_ENDPOINT,
        json_body=payload,
    )

    result = _validate_response(
        result=result,
        response_name="OPRET_BORGER",
    )

    citizen_id = result.get(
        "citizenId"
    )

    if (
        not isinstance(citizen_id, str)
        or not citizen_id.strip()
    ):
        raise RuntimeError(
            "FASIT oprettede borgeren, men responsen "
            "manglede citizenId."
        )

    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    await asyncio.sleep(3)

    return validated_citizen_id
# ---------------------------------------------------------------------------
# Borgerdata og overblik
# ---------------------------------------------------------------------------

async def BORGER_INFORMATION(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter borgerens grundlæggende information
    og myndighedskontekst.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
    Hele FASITs response som en dictionary.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
    }

    result = await api_client.post(
        endpoint=BORGER_INFORMATION_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="BORGER_INFORMATION",
    )


async def hent_borger_adressehistorik(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter borgerens adressehistorik.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
    Hele FASITs response som en dictionary.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
    }

    result = await api_client.post(
        endpoint=BORGER_ADRESSEHISTORIK_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="BORGER_ADRESSEHISTORIK",
    )


async def hent_borgeroverblik_beskaeftigelse(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter borgeroverbliksdata for beskæftigelse.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
    Hele FASITs response som en dictionary.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
    }

    result = await api_client.post(
        endpoint=BORGEROVERBLIK_BESKAEFTIGELSE_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="BORGEROVERBLIK_BESKAEFTIGELSE",
    )


async def hent_borgeropgaver_metadata(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter metadata for alle borgerens opgaver.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
    Hele FASITs response som en dictionary.

    Filteret allTasks sættes til True, så metadata
    omfatter alle borgerens opgaver.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
        "filter": {
            "allTasks": True,
        },
    }

    result = await api_client.post(
        endpoint=CITIZEN_TASKS_METADATA_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="CITIZEN_TASKS_METADATA",
    )

async def opret_borgeropgave(
    api_client: FasitApiClient,
    *,
    citizen_id: str,
    forfaldsdato: DatoType,
    titel: str,
    category_id: str,
    case_id: str,
    responsible_case_worker_id: str,
    responsible_team_id: str,
    case_type: str,
    beskrivelse: str = "",
    task_status: str = "Planlagt",
    ventetid_sekunder: float = 1.0,
    bekraeft_foer_oprettelse: bool = False,
) -> dict[str, Any]:
    """Opretter og efterkontrollerer en borgeropgave i FASIT.

    Funktionen:

    1. Validerer inputværdierne.
    2. Opretter opgaven i FASIT.
    3. Venter det angivne antal sekunder.
    4. Henter borgerens opgavemetadata.
    5. Kontrollerer title, dueDate, taskStatus og caseType.
    6. Returnerer den bekræftede opgave.

    task_status er som standard "Planlagt", men kan
    overskrives ved kaldet.

    Funktionen kaster RuntimeError, hvis opgaven ikke
    kan findes efter oprettelsen.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    validated_category_id = _validate_uuid(
        value=category_id,
        field_name="category_id",
    )

    validated_case_id = _validate_uuid(
        value=case_id,
        field_name="case_id",
    )

    validated_case_worker_id = _validate_uuid(
        value=responsible_case_worker_id,
        field_name="responsible_case_worker_id",
    )

    validated_team_id = _validate_uuid(
        value=responsible_team_id,
        field_name="responsible_team_id",
    )

    if not isinstance(titel, str):
        raise ValueError(
            "titel skal være en tekstværdi."
        )

    normalized_title = " ".join(
        titel.split()
    )

    if not normalized_title:
        raise ValueError(
            "titel må ikke være tom."
        )

    if not isinstance(beskrivelse, str):
        raise ValueError(
            "beskrivelse skal være en tekstværdi."
        )

    if (
        not isinstance(case_type, str)
        or not case_type.strip()
    ):
        raise ValueError(
            "case_type skal være en ikke-tom tekstværdi."
        )

    normalized_case_type = " ".join(
        case_type.split()
    )

    if (
        not isinstance(task_status, str)
        or not task_status.strip()
    ):
        raise ValueError(
            "task_status skal være en ikke-tom tekstværdi."
        )

    normalized_task_status = " ".join(
        task_status.split()
    )

    if (
        not isinstance(ventetid_sekunder, (int, float))
        or isinstance(ventetid_sekunder, bool)
    ):
        raise ValueError(
            "ventetid_sekunder skal være et tal."
        )

    if ventetid_sekunder < 0:
        raise ValueError(
            "ventetid_sekunder må ikke være negativ."
        )

    parsed_due_date = _parse_dansk_dato(
        dato=forfaldsdato,
        feltnavn="forfaldsdato",
    )

    formatted_due_date = _dato_til_fasit_utc(
        dato=parsed_due_date,
        feltnavn="forfaldsdato",
    )

    payload = {
        "citizenId": validated_citizen_id,
        "dueDate": formatted_due_date,
        "description": beskrivelse.strip(),
        "title": normalized_title,
        "categoryId": validated_category_id,
        "caseId": validated_case_id,
        "responsibleCaseWorkerId": (
            validated_case_worker_id
        ),
        "responsibleTeamId": validated_team_id,
    }

    # Stop lige foer API-kaldet, der opretter opgaven.

    if bekraeft_foer_oprettelse:
        breakpoint()
        try:
            svar = await asyncio.to_thread(
                input, "Skriv OPRET for at oprette opgaven i FASIT: "
            )
        except EOFError as error:
            raise RuntimeError("Ingen godkendelse. Opgaven blev ikke sendt.") from error
        if svar.strip() != "OPRET":
            raise RuntimeError("Oprettelsen blev afbrudt. Opgaven blev ikke sendt.")

    creation_result = await api_client.post(
        endpoint=OPRET_BORGEROPGAVE_ENDPOINT,
        json_body=payload,
    )

    _validate_response(
        result=creation_result,
        response_name="OPRET_BORGEROPGAVE",
    )

    # Vent på, at den nyoprettede opgave bliver tilgængelig
    # i endpointet for borgerens opgavemetadata.
    await asyncio.sleep(
        float(ventetid_sekunder)
    )

    tasks_result = await hent_borgeropgaver_metadata(
        api_client=api_client,
        citizen_id=validated_citizen_id,
    )

    expected_due_date = _parse_expected_due_date(
        parsed_due_date
    )

    matching_task = _find_matching_task(
        tasks_result,
        expected_title=normalized_title,
        expected_due_date=expected_due_date,
        expected_task_status=normalized_task_status,
        expected_case_type=normalized_case_type,
    )

    if matching_task is None:
        raise RuntimeError(
            "Opgaven blev sendt til oprettelse, men kunne "
            "ikke bekræftes efterfølgende. Der blev ikke "
            "fundet en opgave med følgende værdier: "
            f"title={normalized_title!r}, "
            f"dueDate={expected_due_date.isoformat()!r}, "
            f"taskStatus={normalized_task_status!r}, "
            f"caseType={normalized_case_type!r}."
        )

    return matching_task



async def JOURNAL_OG_DOKUMENTER(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter borgerens aktive journalnotater og dokumenter.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
    Hele FASITs response som en dictionary.

    Kaldet:
    - medtager kun aktive journalposter,
    - anvender ingen øvrige filtre,
    - henter op til 10.000 poster,
    - sorterer efter hændelsesdato faldende.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
        "filterRequest": {
            "filterStatus": "onlyActive",
            "contentTypes": [],
            "cases": [],
            "assignments": [],
            "createdBy": [],
            "sources": [],
            "hasAttachments": [],
        },
        "pageRequest": {
            "pageNumber": 0,
            "pageSize": 10000,
        },
        "sortRequest": {
            "sortBy": "eventDate",
            "sortOrder": "descending",
        },
    }

    result = await api_client.post(
        endpoint=JOURNAL_OG_DOKUMENTER_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="JOURNAL_OG_DOKUMENTER",
    )


async def FORSOERGELSES_HISTORIK(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter borgerens forsørgelseshistorik.

    Parametre:
    - api_client: Den fælles FasitApiClient for processen.
    - citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
    Hele FASITs response som en dictionary.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
    }

    result = await api_client.post(
        endpoint=FORSOERGELSES_HISTORIK_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="FORSOERGELSES_HISTORIK",
    )


async def SAGER(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter en borgers sager i FASIT.

    Parametre:
        api_client: Den fælles FasitApiClient for processen.
        citizen_id: Borgerens FASIT-id fra hent_borger_id().

    Output:
        Hele FASIT-svaret som en dictionary. Sagerne ligger i
        result["cases"], som er en liste af dictionaries.

    Eksempel på svar (navn og id'er er erstattet af pladsholdere):
        {
            "cases": [
                {
                    "caseId": "<sagens UUID>",
                    "caseTypeName": "Sygedagpenge",
                    "caseTypeId": "<sagstypens UUID>",
                    "targetGroupName": "Sygedagpengemodtagere",
                    "targetGroupId": "<målgruppens UUID>",
                    "startDate": "2024-05-22T12:00:00+02:00",
                    "citizenId": "<borgerens UUID>",
                    "caseStatus": "active",
                    "responsibleCaseworkerName": "<sagsbehandlerens navn>",
                    "responsibleCaseworkerId": "<sagsbehandlerens UUID>",
                    "personCategoryName": "Visitationskategori 2",
                    "personCategoryId": "<personkategoriens UUID>"
                }
            ]
        }

    caseId er sagens tekniske id. Det viste svar indeholder ikke
    et separat sagsnummer. Den kaldende proces vælger selv sagen.
    """
    validated_citizen_id = _validate_citizen_id(citizen_id)
    payload = {
        "citizenId": validated_citizen_id,
    }
    result = await api_client.post(
        endpoint=SAGER_ENDPOINT,
        json_body=payload,
    )
    return _validate_response(
        result=result,
        response_name="SAGER",
    )


# ---------------------------------------------------------------------------
# Oplysningsskemaer
# ---------------------------------------------------------------------------

async def hent_liste_oplysningsskemaer(
    api_client: FasitApiClient,
    *,
    created_after: str = "2025-06-16T22:00:00Z",
    target_group_id: str = OPLYSNINGSSKEMA_TARGET_GROUP_ID,
    case_statuses: list[str] | None = None,
    page_size: int = 250,
) -> list[dict[str, Any]]:
    """
    Henter alle oplysningsskemaer som individuelle rækker.

    Funktionen håndterer automatisk paginering ved at kalde
    FASIT med pageNumber 0, 1, 2 osv.

    Feltet "id" omdøbes til "citizenid" i hver række.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - created_after: Medtag sager oprettet efter tidspunktet.
    - target_group_id: Målgruppe-id for oplysningsskemaer.
    - case_statuses: Sagsstatusser, eksempelvis ["1", "3"].
    - page_size: Antal resultater pr. API-kald, maksimalt 250.

    Output:
    En liste med alle normaliserede rækker fra samtlige sider.

    Eksempel:
    [
        {
            "citizenid": "...",
            "CitizenCprFormatted": "...",
            "Cases.CreatedOn": "...",
        }
    ]
    """
    if not isinstance(created_after, str):
        raise ValueError(
            "created_after skal være en tekstværdi."
        )

    normalized_created_after = (
        created_after.strip()
    )

    if not normalized_created_after:
        raise ValueError(
            "created_after må ikke være tom."
        )

    validated_target_group_id = (
        _validate_target_group_id(
            target_group_id
        )
    )

    if case_statuses is None:
        normalized_case_statuses = [
            "1",
            "3",
        ]
    else:
        if not isinstance(case_statuses, list):
            raise ValueError(
                "case_statuses skal være en liste."
            )

        normalized_case_statuses: list[str] = []

        for status in case_statuses:
            if not isinstance(status, str):
                raise ValueError(
                    "Alle værdier i case_statuses "
                    "skal være tekstværdier."
                )

            normalized_status = status.strip()

            if not normalized_status:
                raise ValueError(
                    "case_statuses må ikke indeholde "
                    "tomme værdier."
                )

            normalized_case_statuses.append(
                normalized_status
            )

    if (
        not isinstance(page_size, int)
        or isinstance(page_size, bool)
    ):
        raise ValueError(
            "page_size skal være et heltal."
        )

    if page_size < 1 or page_size > 250:
        raise ValueError(
            "page_size skal være mellem 1 og 250."
        )

    page_number = 0
    page_count = 0

    alle_raekker: list[dict[str, Any]] = []

    reported_total: int | None = None
    reported_page_count: int | None = None

    while True:
        payload = {
            "body": {
                "universe": "citizen",
                "usePreviewVersion": False,
                "queryType": "fasitDsl",
                "query": {
                    "condition": "and",
                    "rules": [
                        {
                            "rules": [
                                {
                                    "field": (
                                        "Cases.CaseStatus"
                                    ),
                                    "operator": "in",
                                    "value": (
                                        normalized_case_statuses
                                    ),
                                },
                                {
                                    "field": (
                                        "Cases.TargetGroup"
                                    ),
                                    "operator": "eq",
                                    "value": [
                                        validated_target_group_id
                                    ],
                                },
                                {
                                    "field": (
                                        "Cases.CreatedOn"
                                    ),
                                    "operator": "gt",
                                    "value": (
                                        normalized_created_after
                                    ),
                                },
                            ],
                            "condition": "and",
                            "cardinality": "any",
                            "type": "Cases",
                        }
                    ],
                },
                "dslVersion": "1.0.0",
                "resultType": "Cases",
                "columns": [
                    {
                        "name": "CitizenCprFormatted",
                    },
                    {
                        "name": "Cases.CreatedOn",
                    },
                ],
                "sortColumns": [
                    {
                        "desc": False,
                        "name": "CitizenFullName",
                    }
                ],
                "columnFilters": [],
                "embeddedSortColumns": [],
            },
            "pageNumber": page_number,
            "pageSize": page_size,
            "embeddedPageNumber": 0,
            "embeddedPageSize": 100,
        }

        print(
            f"Henter side {page_number + 1}: "
            f"pageNumber={page_number}, "
            f"pageSize={page_size}"
        )

        page_result = await api_client.post(
            endpoint=LISTE_SEARCH_ENDPOINT,
            json_body=payload,
        )

        page_result = _validate_response(
            result=page_result,
            response_name=(
                f"{LISTE_OPLYSNINGSSKEMAER} "
                f"side {page_number + 1}"
            ),
        )

        search_result = page_result.get(
            "searchResult"
        )

        if not isinstance(search_result, dict):
            raise RuntimeError(
                "FASIT-responsen manglede en "
                "dictionary i feltet 'searchResult'."
            )

        rows = search_result.get(
            "rows"
        )

        if not isinstance(rows, list):
            raise RuntimeError(
                "FASIT-responsens searchResult "
                "manglede en liste i feltet 'rows'. "
                f"Felter i searchResult: "
                f"{list(search_result.keys())}"
            )

        if reported_total is None:
            total_value = search_result.get(
                "totalResultsCount"
            )

            if (
                isinstance(total_value, int)
                and not isinstance(total_value, bool)
            ):
                reported_total = total_value

        if reported_page_count is None:
            page_count_value = search_result.get(
                "resultsPagesCount"
            )

            if (
                isinstance(page_count_value, int)
                and not isinstance(
                    page_count_value,
                    bool,
                )
            ):
                reported_page_count = (
                    page_count_value
                )

        normaliserede_raekker: list[
            dict[str, Any]
        ] = []

        for row_number, row in enumerate(
            rows,
            start=1,
        ):
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"Række {row_number} på side "
                    f"{page_number + 1} var ikke "
                    "en dictionary."
                )

            normaliseret_raekke = dict(
                row
            )

            if "id" in normaliseret_raekke:
                original_id = (
                    normaliseret_raekke.pop("id")
                )

                existing_citizen_id = (
                    normaliseret_raekke.get(
                        "citizenid"
                    )
                )

                if (
                    existing_citizen_id is not None
                    and existing_citizen_id
                    != original_id
                ):
                    raise RuntimeError(
                        "Rækken indeholdt både 'id' "
                        "og 'citizenid' med forskellige "
                        "værdier."
                    )

                normaliseret_raekke[
                    "citizenid"
                ] = original_id

            normaliserede_raekker.append(
                normaliseret_raekke
            )

        alle_raekker.extend(
            normaliserede_raekker
        )

        page_count += 1
        number_of_rows = len(rows)

        print(
            f"Side {page_number + 1}: "
            f"{number_of_rows} poster. "
            f"Samlet hentet: {len(alle_raekker)}."
        )

        if number_of_rows == 0:
            break

        if (
            reported_total is not None
            and len(alle_raekker) >= reported_total
        ):
            break

        if (
            reported_page_count is not None
            and page_count >= reported_page_count
        ):
            break

        if (
            reported_total is None
            and reported_page_count is None
            and number_of_rows < page_size
        ):
            break

        page_number += 1

    if (
        reported_total is not None
        and len(alle_raekker) < reported_total
    ):
        raise RuntimeError(
            "Ikke alle oplysningsskemaer blev hentet. "
            f"FASIT oplyste {reported_total}, men "
            f"funktionen hentede {len(alle_raekker)}."
        )

    if (
        reported_total is not None
        and len(alle_raekker) > reported_total
    ):
        alle_raekker = alle_raekker[
            :reported_total
        ]

    print()
    print(
        "LISTE_OPLYSNINGSSKEMAER er hentet."
    )
    print(
        "Antal hentede rækker: "
        f"{len(alle_raekker)}"
    )
    print(
        "Antal udførte sidekald: "
        f"{page_count}"
    )

    return alle_raekker

#Hent Aktivitetsparate kontanthjælpsmodtagere over 30 - afklaringsretten.

async def hent_aktivitetsparate_kontanthjaelpsmodtagere_over_30(
    api_client: FasitApiClient,
    *,
    target_group_id: str = AKTIVITETSPARATE_TARGET_GROUP_ID,
    primary_case_statuses: list[str] | None = None,
    page_size: int = 250,
) -> list[dict[str, Any]]:
    """
    Henter alle aktivitetsparate kontanthjælpsmodtagere
    over 30 år som individuelle rækker.

    Funktionen håndterer automatisk paginering ved at
    kalde FASIT med pageNumber 0, 1, 2 osv.

    Feltet "id" omdøbes til "citizenid" i hver række.

    Søgekriterier:
    - Primær sagsstatus er 1 eller 3.
    - Sagens målgruppe matcher target_group_id.
    - Sagens slutdato er dags dato eller senere,
      eller sagens slutdato er tom.
    - Borgerens alder er over 29 år.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - target_group_id: Målgruppe-id for søgningen.
    - primary_case_statuses: Primære sagsstatusser.
    - page_size: Antal resultater pr. API-kald,
      maksimalt 250.

    Output:
    En liste med alle normaliserede rækker fra
    samtlige sider.
    """
    validated_target_group_id = (
        _validate_target_group_id(
            target_group_id
        )
    )

    if primary_case_statuses is None:
        normalized_primary_case_statuses = [
            "1",
            "3",
        ]
    else:
        if not isinstance(
            primary_case_statuses,
            list,
        ):
            raise ValueError(
                "primary_case_statuses skal være "
                "en liste."
            )

        normalized_primary_case_statuses: list[str] = []

        for status in primary_case_statuses:
            if not isinstance(status, str):
                raise ValueError(
                    "Alle værdier i "
                    "primary_case_statuses skal "
                    "være tekstværdier."
                )

            normalized_status = status.strip()

            if not normalized_status:
                raise ValueError(
                    "primary_case_statuses må ikke "
                    "indeholde tomme værdier."
                )

            normalized_primary_case_statuses.append(
                normalized_status
            )

    if not normalized_primary_case_statuses:
        raise ValueError(
            "primary_case_statuses må ikke være tom."
        )

    if (
        not isinstance(page_size, int)
        or isinstance(page_size, bool)
    ):
        raise ValueError(
            "page_size skal være et heltal."
        )

    if page_size < 1 or page_size > 250:
        raise ValueError(
            "page_size skal være mellem 1 og 250."
        )

    page_number = 0
    page_count = 0

    alle_raekker: list[dict[str, Any]] = []

    reported_total: int | None = None
    reported_page_count: int | None = None

    while True:
        payload = (
            _create_aktivitetsparate_over_30_payload(
                target_group_id=(
                    validated_target_group_id
                ),
                primary_case_statuses=(
                    normalized_primary_case_statuses
                ),
                page_number=page_number,
                page_size=page_size,
            )
        )

        print(
            f"Henter side {page_number + 1}: "
            f"pageNumber={page_number}, "
            f"pageSize={page_size}"
        )

        page_result = await api_client.post(
            endpoint=LISTE_SEARCH_ENDPOINT,
            json_body=payload,
        )

        page_result = _validate_response(
            result=page_result,
            response_name=(
                f"{AKTIVITETSPARATE_KONTANTHJAELPSMODTAGERE_OVER_30} "
                f"side {page_number + 1}"
            ),
        )

        search_result = page_result.get(
            "searchResult"
        )

        if not isinstance(search_result, dict):
            raise RuntimeError(
                "FASIT-responsen manglede en "
                "dictionary i feltet 'searchResult'."
            )

        rows = search_result.get(
            "rows"
        )

        if not isinstance(rows, list):
            raise RuntimeError(
                "FASIT-responsens searchResult "
                "manglede en liste i feltet 'rows'. "
                "Felter i searchResult: "
                f"{list(search_result.keys())}"
            )

        if reported_total is None:
            total_value = search_result.get(
                "totalResultsCount"
            )

            if (
                isinstance(total_value, int)
                and not isinstance(
                    total_value,
                    bool,
                )
            ):
                reported_total = total_value

        if reported_page_count is None:
            page_count_value = search_result.get(
                "resultsPagesCount"
            )

            if (
                isinstance(page_count_value, int)
                and not isinstance(
                    page_count_value,
                    bool,
                )
            ):
                reported_page_count = (
                    page_count_value
                )

        normaliserede_raekker: list[
            dict[str, Any]
        ] = []

        for row_number, row in enumerate(
            rows,
            start=1,
        ):
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"Række {row_number} på side "
                    f"{page_number + 1} var ikke "
                    "en dictionary."
                )

            normaliseret_raekke = dict(
                row
            )

            if "id" in normaliseret_raekke:
                original_id = (
                    normaliseret_raekke.pop(
                        "id"
                    )
                )

                existing_citizen_id = (
                    normaliseret_raekke.get(
                        "citizenid"
                    )
                )

                if (
                    existing_citizen_id is not None
                    and existing_citizen_id
                    != original_id
                ):
                    raise RuntimeError(
                        f"Række {row_number} på side "
                        f"{page_number + 1} indeholdt "
                        "både 'id' og 'citizenid' med "
                        "forskellige værdier."
                    )

                normaliseret_raekke[
                    "citizenid"
                ] = original_id

            normaliserede_raekker.append(
                normaliseret_raekke
            )

        alle_raekker.extend(
            normaliserede_raekker
        )

        page_count += 1
        number_of_rows = len(rows)

        print(
            f"Side {page_number + 1}: "
            f"{number_of_rows} poster. "
            f"Samlet hentet: {len(alle_raekker)}."
        )

        if reported_total is not None:
            print(
                "Samlet antal oplyst af FASIT: "
                f"{reported_total}"
            )

        if reported_page_count is not None:
            print(
                "Antal sider oplyst af FASIT: "
                f"{reported_page_count}"
            )

        if number_of_rows == 0:
            break

        if (
            reported_total is not None
            and len(alle_raekker) >= reported_total
        ):
            break

        if (
            reported_page_count is not None
            and page_count >= reported_page_count
        ):
            break

        if (
            reported_total is None
            and reported_page_count is None
            and number_of_rows < page_size
        ):
            break

        page_number += 1

    if (
        reported_total is not None
        and len(alle_raekker) < reported_total
    ):
        raise RuntimeError(
            "Ikke alle aktivitetsparate "
            "kontanthjælpsmodtagere blev hentet. "
            f"FASIT oplyste {reported_total}, men "
            f"funktionen hentede {len(alle_raekker)}."
        )

    if (
        reported_total is not None
        and len(alle_raekker) > reported_total
    ):
        alle_raekker = alle_raekker[
            :reported_total
        ]

    if (
        reported_page_count is not None
        and page_count != reported_page_count
    ):
        raise RuntimeError(
            "Antallet af udførte sidekald matcher "
            "ikke FASITs oplyste sideantal. "
            f"Udførte sidekald: {page_count}. "
            f"Oplyste sider: {reported_page_count}."
        )

    print()
    print(
        "AKTIVITETSPARATE_"
        "KONTANTHJAELPSMODTAGERE_OVER_30 "
        "er hentet."
    )
    print(
        "Antal hentede rækker: "
        f"{len(alle_raekker)}"
    )
    print(
        "Antal udførte sidekald: "
        f"{page_count}"
    )

    return alle_raekker

# ---------------------------------------------------------------------------
# Persongrupper og persongruppemarkeringer
# ---------------------------------------------------------------------------

async def PERSONGRUPPE(
    api_client: FasitApiClient,
) -> dict[str, Any]:
    """
    Henter listen over tilgængelige persongrupper.

    Output:
    Hele FASITs response som en dictionary.

    Responsen forventes at indeholde:
    {
        "personGroups": [...]
    }
    """
    result = await api_client.get(
        endpoint=PERSONGRUPPE_ENDPOINT,
    )

    result = _validate_response(
        result=result,
        response_name="PERSONGRUPPE",
    )

    person_groups = result.get(
        "personGroups"
    )

    if not isinstance(person_groups, list):
        raise RuntimeError(
            "PERSONGRUPPE-responsen manglede "
            "en liste i feltet 'personGroups'."
        )

    return result


async def hent_persongruppemarkeringer(
    api_client: FasitApiClient,
    citizen_id: str,
) -> dict[str, Any]:
    """
    Henter borgerens eksisterende persongruppemarkeringer.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - citizen_id: Borgerens FASIT-id.

    Output:
    Hele FASITs response som en dictionary.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    payload = {
        "citizenId": validated_citizen_id,
    }

    result = await api_client.post(
        endpoint=PERSONGRUPPEMARKERINGER_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="PERSONGRUPPEMARKERINGER",
    )


async def opret_persongruppemarkering(
    api_client: FasitApiClient,
    *,
    startdato: DatoType,
    slutdato: DatoType,
    citizen_id: str,
    persongruppenavn: str,
) -> dict[str, Any]:
    """
    Opretter en persongruppemarkering på en borger.

    Funktionen:
    1. Validerer citizenId.
    2. Validerer start- og slutdato.
    3. Henter alle persongrupper via PERSONGRUPPE.
    4. Finder en aktiv persongruppe ud fra navnet.
    5. Anvender persongruppens id i oprettelseskaldet.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - startdato: Markeringens startdato.
    - slutdato: Markeringens slutdato.
    - citizen_id: Borgerens FASIT-id.
    - persongruppenavn: Det præcise navn på persongruppen.

    Output:
    Hele FASITs response fra oprettelsen.
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    parsed_startdato = _parse_dansk_dato(
        dato=startdato,
        feltnavn="startdato",
    )

    parsed_slutdato = _parse_dansk_dato(
        dato=slutdato,
        feltnavn="slutdato",
    )

    if parsed_slutdato < parsed_startdato:
        raise ValueError(
            "slutdato må ikke ligge før startdato."
        )

    formatted_startdato = _dato_til_fasit_utc(
        dato=parsed_startdato,
        feltnavn="startdato",
    )

    formatted_slutdato = _dato_til_fasit_utc(
        dato=parsed_slutdato,
        feltnavn="slutdato",
    )

    person_group_result = await PERSONGRUPPE(
        api_client=api_client,
    )

    person_groups = person_group_result.get(
        "personGroups"
    )

    if not isinstance(person_groups, list):
        raise RuntimeError(
            "PERSONGRUPPE-responsen manglede "
            "en liste i feltet 'personGroups'."
        )

    person_group_id = _find_person_group_id(
        person_groups=person_groups,
        persongruppenavn=persongruppenavn,
    )

    payload = {
        "startDate": formatted_startdato,
        "endDate": formatted_slutdato,
        "citizenId": validated_citizen_id,
        "personGroupId": person_group_id,
    }

    result = await api_client.post(
        endpoint=OPRET_PERSONGRUPPEMARKERING_ENDPOINT,
        json_body=payload,
    )

    return _validate_response(
        result=result,
        response_name="OPRET_PERSONGRUPPEMARKERING",
    )


# ---------------------------------------------------------------------------
# Kommunens markeringer
# ---------------------------------------------------------------------------

async def opret_kommunens_markeringer(
    api_client: FasitApiClient,
    citizen_id: str,
    tekst: str | None = None,
    kun_laes: bool = True,
) -> dict[str, Any]:
    """
    Læser, opdaterer eller sletter importantNote2.

    Parametre:
    - api_client: Den fælles FasitApiClient.
    - citizen_id: Borgerens FASIT-id.
    - tekst:
      - Tekstværdi: Feltet opdateres med teksten.
      - Tom tekst "": Feltets indhold slettes.
      - None: Kun tilladt, når kun_laes er True.
    - kun_laes:
      - True: Feltet læses uden ændringer.
      - False: Feltet opdateres eller slettes.

    Output ved læsning:
    {
        "updated": False,
        "field": "importantNote2",
        "value": "...",
        "isEmpty": False
    }

    Output ved opdatering eller sletning:
    {
        "updated": True,
        "field": "importantNote2",
        "previousValue": "...",
        "newValue": "",
        "deleted": True,
        "result": {...}
    }
    """
    validated_citizen_id = _validate_citizen_id(
        citizen_id
    )

    if not isinstance(kun_laes, bool):
        raise ValueError(
            "kun_laes skal være True eller False."
        )

    notes_result = await api_client.post(
        endpoint=KOMMUNENS_MARKERINGER_NOTER_ENDPOINT,
        json_body={
            "citizenId": validated_citizen_id,
        },
    )

    notes_result = _validate_response(
        result=notes_result,
        response_name="HENT_KOMMUNENS_MARKERINGER",
    )

    notes = notes_result.get(
        "notes"
    )

    if not isinstance(notes, dict):
        raise RuntimeError(
            "Responsen fra getnotesforcitizen "
            "manglede en dictionary i feltet 'notes'."
        )

    current_value = notes.get(
        "importantNote2"
    )

    if current_value is None:
        current_value = ""

    if not isinstance(current_value, str):
        raise RuntimeError(
            "Feltet 'importantNote2' havde et "
            "uventet format. Forventede tekst eller null."
        )

    if kun_laes:
        return {
            "updated": False,
            "field": "importantNote2",
            "value": current_value,
            "isEmpty": not current_value.strip(),
        }

    if tekst is None:
        raise ValueError(
            "tekst skal angives, når kun_laes er False. "
            "Brug en tom tekstværdi \"\" for at slette "
            "indholdet."
        )

    if not isinstance(tekst, str):
        raise ValueError(
            "tekst skal være en tekstværdi."
        )

    new_value = tekst.strip()

    if current_value == new_value:
        return {
            "updated": False,
            "field": "importantNote2",
            "previousValue": current_value,
            "newValue": new_value,
            "deleted": new_value == "",
            "reason": (
                "Feltet indeholder allerede "
                "den ønskede værdi."
            ),
        }

    updated_notes = dict(
        notes
    )

    updated_notes["importantNote2"] = (
        new_value
    )

    payload = {
        "citizenId": validated_citizen_id,
        "notes": updated_notes,
    }

    update_result = await api_client.post(
        endpoint=OPDATER_KOMMUNENS_MARKERINGER_ENDPOINT,
        json_body=payload,
    )

    update_result = _validate_response(
        result=update_result,
        response_name="OPDATER_KOMMUNENS_MARKERINGER",
    )

    return {
        "updated": True,
        "field": "importantNote2",
        "previousValue": current_value,
        "newValue": new_value,
        "deleted": new_value == "",
        "result": update_result,
    }