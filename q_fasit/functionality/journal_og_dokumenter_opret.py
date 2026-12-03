from __future__ import annotations

import asyncio
from collections.abc import Collection
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from playwright.async_api import (
    Error as PlaywrightError,
    Locator,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    expect,
)

from q_fasit.utils import wait_for_page_ready


FASIT_BASE_URL = "https://haderslev.schultzfasit.dk"
JOURNAL_URL_TEMPLATE = (
    FASIT_BASE_URL
    + "/citizen/authority/{citizen_id}/journal/note/create"
    "?opticId=beskaeftigelse-standard"
)

# FASITs eget gemmekald, observeret ved klik på Udfør.
# Dette modul lytter efter svaret. Det sender ikke selv et POST-kald.
JOURNAL_CREATE_API_URL = (
    "https://jobcenter-bff.schultzfasit.dk"
    "/api/citizen/journal/queries/createjournalnote"
)

BILAGSTITEL_PREFIX = "Bilag - "
UPLOAD_URL_PATTERN = "**/DocumentArchive/UploadForm?**"


def _required_text(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} skal være tekst.")

    value = " ".join(value.split())
    if not value:
        raise ValueError(f"{field_name} må ikke være tom.")

    return value


def _validate_date(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None

    value = _required_text(value, field_name)
    try:
        datetime.strptime(value, "%d-%m-%Y")
    except ValueError as error:
        raise ValueError(
            f"{field_name} skal have formatet dd-mm-yyyy."
        ) from error

    return value


def _validate_time(value: str, field_name: str) -> str:
    value = _required_text(value, field_name)
    try:
        datetime.strptime(value, "%H:%M")
    except ValueError as error:
        raise ValueError(
            f"{field_name} skal have formatet HH:MM, fx 11:00."
        ) from error

    return value


def _document_size(document: Path) -> int:
    if not document.is_file():
        raise FileNotFoundError(
            f"Bilaget findes ikke eller er ikke en almindelig fil: {document}"
        )

    size = document.stat().st_size
    if size == 0:
        raise ValueError(f"Bilaget er tomt og kan ikke vedhæftes: {document}")

    return size


def _normalise_documents(
    documents: Collection[str | Path] | None,
) -> list[Path]:
    """Validerer stierne til originalfilerne og gør dem absolutte.

    Brug en liste eller tuple med stier, også når der kun er ét bilag.
    Hver sti kan være str eller Path. Brug None eller en tom samling
    for ingen bilag. Relative stier regnes fra programmets arbejdsmappe.

    Returnerer absolutte stier i samlingens gennemløbsrækkefølge.
    Hver sti skal pege på en eksisterende fil, der ikke er tom.
    """
    if documents is None:
        return []

    if isinstance(documents, (str, bytes, Path)):
        raise TypeError(
            "documents skal være en samling af filstier eller None. "
            "Brug fx documents=[PATH]."
        )

    result: list[Path] = []
    for index, document in enumerate(documents, start=1):
        if not isinstance(document, (str, Path)):
            raise TypeError(f"Bilag nummer {index} skal være str eller Path.")

        path = Path(document).expanduser().resolve()
        _document_size(path)
        result.append(path)

    return result


async def _visible(
    page: Page,
    selectors: list[str],
    timeout: int,
) -> Locator:
    """Finder den første synlige locator blandt alternativerne."""
    last_error: Exception | None = None

    for selector in selectors:
        locator = page.locator(selector).first
        try:
            await locator.wait_for(
                state="visible",
                timeout=min(timeout, 3_000),
            )
            return locator
        except PlaywrightTimeoutError as error:
            last_error = error

    raise RuntimeError(
        f"Kunne ikke finde et synligt element. Selectors: {selectors}"
    ) from last_error


async def _field(page: Page, label: str, timeout: int) -> Locator:
    """Finder et synligt tekstfelt, aldrig en combobox."""
    normalized_label = " ".join(label.split()).casefold()

    async def accessible_name_matches(locator: Locator) -> bool:
        name = await locator.evaluate(
            r"""
            element => {
                const labelledBy = element.getAttribute("aria-labelledby");
                if (labelledBy) {
                    const text = labelledBy.trim().split(/\s+/)
                        .map(id => document.getElementById(id)?.textContent || "")
                        .join(" ").trim();
                    if (text) return text;
                }

                const ariaLabel = element.getAttribute("aria-label");
                if (ariaLabel) return ariaLabel;

                return Array.from(element.labels || [])
                    .map(label => label.textContent || "")
                    .join(" ");
            }
            """,
            timeout=timeout,
        )
        normalized_name = " ".join(str(name or "").split()).casefold()
        return normalized_name.removesuffix("*").strip() == normalized_label

    async def first_valid(
        candidates: list[Locator],
        *,
        require_exact_name: bool = False,
    ) -> Locator | None:
        for candidate in candidates:
            for index in range(await candidate.count()):
                locator = candidate.nth(index)
                if not await locator.is_visible():
                    continue

                is_text_field = await locator.evaluate(
                    """
                    element => {
                        const tag = element.tagName.toLowerCase();
                        const role = (element.getAttribute("role") || "").toLowerCase();
                        const type = (element.getAttribute("type") || "").toLowerCase();
                        return ["input", "textarea"].includes(tag)
                            && role !== "combobox"
                            && ![
                                "button", "checkbox", "file", "hidden",
                                "radio", "reset", "submit"
                            ].includes(type);
                    }
                    """,
                    timeout=timeout,
                )
                if not is_text_field:
                    continue

                if require_exact_name and not await accessible_name_matches(locator):
                    continue

                await locator.scroll_into_view_if_needed(timeout=timeout)
                return locator

        return None

    for _ in range(max(1, timeout // 250)):
        for context in [page, *page.main_frame.child_frames]:
            if normalized_label == "notat":
                candidates = [
                    context.locator('textarea[aria-label="Notat"]'),
                    context.get_by_label("Notat", exact=True).and_(
                        context.locator("textarea")
                    ),
                    context.get_by_role(
                        "textbox",
                        name="Notat",
                        exact=True,
                    ).and_(context.locator("textarea")),
                    context.locator('label:has-text("Notat")').locator(
                        "xpath=following::textarea[1]"
                    ),
                    context.locator(
                        '.MuiFormControl-root:has-text("Notat") textarea'
                    ),
                    context.locator("textarea"),
                ]
            else:
                candidates = [
                    context.get_by_label(label, exact=True),
                    context.get_by_role("textbox", name=label, exact=True),
                    context.locator(
                        f'input[aria-label="{label}"], '
                        f'textarea[aria-label="{label}"]'
                    ),
                    context.locator(f'label:has-text("{label}")').locator(
                        "xpath=following::input[1] | following::textarea[1]"
                    ),
                    context.locator(
                        f'.MuiFormControl-root:has-text("{label}")'
                    ).locator("input:not([role='combobox']), textarea"),
                    context.locator(
                        f'.MuiTextField-root:has-text("{label}")'
                    ).locator("input:not([role='combobox']), textarea"),
                ]

            found = await first_valid(candidates)
            if found is not None:
                return found

            found = await first_valid(
                [
                    context.get_by_label(label, exact=False),
                    context.get_by_role("textbox", name=label, exact=False),
                ],
                require_exact_name=True,
            )
            if found is not None:
                return found

        await asyncio.sleep(0.25)

    raise RuntimeError(f"Kunne ikke finde tekstfeltet {label!r}.")


async def _fill_and_validate(
    locator: Locator,
    value: str,
    field_name: str,
) -> None:
    tag_name = await locator.evaluate("element => element.tagName.toLowerCase()")
    role = (await locator.get_attribute("role") or "").casefold()

    if tag_name not in {"input", "textarea"} or role == "combobox":
        raise RuntimeError(
            f"{field_name} peger ikke på et almindeligt tekstfelt."
        )

    await locator.scroll_into_view_if_needed()
    await locator.fill(value)
    await locator.press("Tab")

    try:
        await expect(locator).to_have_value(value, timeout=5_000)
    except AssertionError as error:
        raise RuntimeError(
            f"{field_name} beholdt ikke den indtastede værdi."
        ) from error


async def _select_combobox(
    page: Page,
    label: str,
    value: str,
    timeout: int,
    *,
    starts_with: bool = False,
) -> str:
    """Vælger første mulighed, men kun hvis teksten matcher."""
    value = _required_text(value, label)
    combobox = await _visible(
        page,
        [
            (
                f"//label[contains(normalize-space(.), '{label}')]"
                "/following::input[@role='combobox'][1]"
            ),
            f"fieldset:has(legend:has-text('{label}')) input[role='combobox']",
            f"input[role='combobox'][aria-label*='{label}']",
        ],
        timeout,
    )

    await expect(combobox).to_be_enabled(timeout=timeout)

    clear_button = combobox.locator(
        "xpath=following-sibling::*"
        "//button[@aria-label='Ryd' or @title='Ryd']"
    ).first

    if await clear_button.is_visible():
        await clear_button.click(timeout=timeout)
    else:
        await combobox.click(timeout=timeout)
        await combobox.press("Control+A", timeout=timeout)
        await combobox.press("Backspace", timeout=timeout)

    await combobox.fill(value, timeout=timeout)
    await expect(combobox).to_have_value(value, timeout=timeout)

    listbox_id = await combobox.get_attribute("aria-controls")
    if listbox_id:
        listbox = page.locator(f"[id='{listbox_id}']").first
    else:
        listbox = page.locator("[role='listbox']:visible").last

    await listbox.wait_for(state="visible", timeout=timeout)

    first_option = listbox.locator("[role='option'][id$='-option-0']").first
    if not await first_option.count():
        first_option = listbox.get_by_role("option").first

    await first_option.wait_for(state="visible", timeout=timeout)
    option_text = " ".join(
        (await first_option.inner_text(timeout=timeout)).split()
    )

    if starts_with:
        matches = option_text.casefold().startswith(value.casefold())
    else:
        matches = option_text.casefold() == value.casefold()

    if not matches:
        raise RuntimeError(
            f"Første mulighed i {label!r} matcher ikke søgeteksten."
        )

    await first_option.click(timeout=timeout)
    await expect(listbox).to_be_hidden(timeout=timeout)
    await expect(combobox).to_have_value(option_text, timeout=timeout)

    return option_text


async def _close_initial_popup(page: Page, session, timeout: int) -> bool:
    """Lukker den separate, indledende journal-popup, hvis den åbnes."""
    deadline = asyncio.get_running_loop().time() + timeout / 1_000

    while asyncio.get_running_loop().time() < deadline:
        for candidate in page.context.pages:
            if candidate == page or candidate.is_closed():
                continue

            candidate_url = candidate.url.casefold()
            if not any(
                marker in candidate_url
                for marker in (
                    "xrmweb.schultzfasit.dk",
                    "newjournalnotecitizen",
                    "/journalnotes/",
                )
            ):
                continue

            await candidate.wait_for_load_state(
                "domcontentloaded",
                timeout=timeout,
            )
            await session.screenshot(
                candidate,
                "journal_popup_foer_lukning",
                always=True,
            )

            close_button = candidate.get_by_role(
                "button",
                name="Luk vindue",
                exact=True,
            ).first

            try:
                async with candidate.expect_event("close", timeout=timeout):
                    await close_button.click(timeout=timeout)
            except Exception:
                if not candidate.is_closed():
                    raise

            await page.bring_to_front()
            return True

        await asyncio.sleep(0.25)

    return False


async def _validate_browser_file_list(
    upload_page: Page,
    document: Path,
    expected_size: int,
    timeout: int,
) -> bool:
    """Validerer kildefilen, hvis FASIT stadig viser den i FileList."""
    file_input = upload_page.locator(
        "#uploadbutton[type='file'], input[type='file']"
    ).first

    try:
        files = await file_input.evaluate(
            """
            element => Array.from(element.files || []).map(file => ({
                name: file.name,
                size: file.size
            }))
            """,
            timeout=min(timeout, 1_000),
        )
    except PlaywrightTimeoutError:
        return False

    if files == []:
        return False

    if (
        len(files) != 1
        or files[0]["name"] != document.name
        or files[0]["size"] != expected_size
    ):
        raise RuntimeError(
            "Browserens FileList matcher ikke det valgte bilags "
            "oprindelige filnavn og størrelse."
        )

    return True


def _attachment_rows(
    page: Page,
    display_title: str,
    expected_file_name: str,
) -> Locator:
    """Finder rækker med både præcis titel og præcist filnavn."""
    return (
        page.get_by_role("row")
        .filter(has=page.get_by_text(display_title, exact=True))
        .filter(has=page.get_by_text(expected_file_name, exact=True))
    )


async def _attach_document(
    page: Page,
    document: Path,
    timeout: int,
) -> dict[str, Any]:
    """Vedhæfter én originalfil og bekræfter en ny række i journalformularen.

    PDF-filer vedhæftes direkte. For andre filendelser vælger funktionen
    Ja til konvertering og klikker Godkend, når forhåndsvisningen er synlig.
    Først når Godkend ikke længere er synlig, eller uploadvinduet er
    lukket, kontrolleres den nye række med forventet titel og filnavn.

    Returnerer oplysninger om kildefilen og bilaget i FASIT.
    file_size er kildefilens størrelse, ikke den konverterede PDFs størrelse.
    file_list_validated angiver, om browserens filvalg kunne kontrolleres.
    """
    document = document.expanduser().resolve()
    source_file_size = _document_size(document)

    title = document.stem
    display_title = f"{BILAGSTITEL_PREFIX}{title}"

    requires_conversion = document.suffix.casefold() != ".pdf"
    expected_file_name = (
        f"{title}.pdf" if requires_conversion else document.name
    )

    attachment_rows = _attachment_rows(page, display_title, expected_file_name)
    count_before = await attachment_rows.count()

    add_button = page.get_by_role("button", name="Tilføj", exact=True)
    await expect(add_button).to_be_visible(timeout=timeout)
    await expect(add_button).to_be_enabled(timeout=timeout)

    async with page.context.expect_page(timeout=timeout) as upload_page_info:
        await add_button.click(timeout=timeout)

    upload_page = await upload_page_info.value
    step = "indlæsning af uploadformularen"

    try:
        await upload_page.wait_for_load_state(
            "domcontentloaded",
            timeout=timeout,
        )
        await upload_page.wait_for_url(UPLOAD_URL_PATTERN, timeout=timeout)

        step = "valg af kildefilen"
        file_input = upload_page.locator("#uploadbutton").first
        if not await file_input.count():
            file_input = upload_page.locator("input[type='file']").first

        await file_input.wait_for(state="attached", timeout=timeout)
        await expect(file_input).to_be_enabled(timeout=timeout)
        await file_input.set_input_files(str(document), timeout=timeout)

        file_list_validated = await _validate_browser_file_list(
            upload_page,
            document,
            source_file_size,
            timeout,
        )

        step = "udfyldning af bilagstitlen"
        title_input = upload_page.locator("#title").first
        if not await title_input.count():
            title_input = upload_page.locator("input[name='title']").first

        await expect(title_input).to_be_visible(timeout=timeout)
        await expect(title_input).to_be_editable(timeout=timeout)
        await title_input.fill(title, timeout=timeout)
        await expect(title_input).to_have_value(title, timeout=timeout)

        step = "klik på Vedhæft"
        attach_button = upload_page.get_by_role(
            "button",
            name="Vedhæft",
            exact=True,
        )
        await expect(attach_button).to_be_visible(timeout=timeout)
        await expect(attach_button).to_be_enabled(timeout=timeout)

        visible_errors = upload_page.locator(
            ".field-validation-error:visible, "
            ".validation-summary-errors:visible, "
            "[role='alert']:visible"
        )
        if any(text.strip() for text in await visible_errors.all_inner_texts()):
            raise RuntimeError("Uploadformularen viser en fejl før upload.")

        if not requires_conversion:
            async with upload_page.expect_event("close", timeout=timeout):
                await attach_button.click(timeout=timeout)
        else:
            await attach_button.click(timeout=timeout)

            step = "klik på Ja i PDF-konverteringsdialogen"
            conversion_dialog = upload_page.locator(
                'div.modal[role="dialog"]:visible'
            ).filter(
                has=upload_page.get_by_text(
                    "Konvertér til pdf-format",
                    exact=True,
                )
            )
            yes_button = conversion_dialog.locator('button[ng-click="accept()"]')
            await expect(yes_button).to_have_text("Ja", timeout=timeout)
            await yes_button.click(timeout=timeout)

            step = "vent på PDF-forhåndsvisningen"
            approve_selector = 'button[ng-click="approveConvertion()"]'
            preview_dialog = upload_page.locator(
                'div.modal[role="dialog"]:visible'
            ).filter(has=upload_page.locator(approve_selector))

            preview_iframe = preview_dialog.locator(
                '.preview-container iframe[src*="/DocumentArchive/openFile"]'
            )
            await expect(preview_iframe).to_be_visible(timeout=timeout)

            step = "klik på Godkend i PDF-forhåndsvisningen"
            approve_button = preview_dialog.locator(approve_selector)
            await expect(approve_button).to_have_text("Godkend", timeout=timeout)
            await expect(approve_button).to_be_visible(timeout=timeout)
            await expect(approve_button).to_be_enabled(timeout=timeout)

            try:
                await approve_button.click(timeout=timeout)
            except PlaywrightError:
                # Vinduet kan lukke, mens Playwright afslutter klikket.
                if not upload_page.is_closed():
                    raise

            step = "kontrol af, at Godkend forsvinder efter klik"
            if not upload_page.is_closed():
                try:
                    await approve_button.wait_for(
                        state="hidden",
                        timeout=timeout,
                    )
                except PlaywrightTimeoutError as error:
                    if not upload_page.is_closed():
                        raise RuntimeError(
                            "Der blev klikket på Godkend, men knappen "
                            "forsvandt ikke inden timeout. "
                            "Bilagsrækken er endnu ikke kontrolleret."
                        ) from error
                except PlaywrightError:
                    if not upload_page.is_closed():
                        raise

            print(
                f"Godkendelsestrinnet afsluttet for {document.name!r}. "
                "Kontrollerer bilagsrækken."
            )

        step = "kontrol af den nye bilagsrække efter upload"
        await page.bring_to_front()
        await expect(attachment_rows).to_have_count(
            count_before + 1,
            timeout=timeout,
        )
        await expect(attachment_rows.last).to_be_visible(timeout=timeout)

    except Exception as error:
        try:
            screenshot_page = page if upload_page.is_closed() else upload_page
            if not screenshot_page.is_closed():
                await screenshot_page.screenshot(
                    path="FEJL_upload_bilag.png",
                    full_page=True,
                    timeout=5_000,
                )
        except Exception as screenshot_error:
            print(f"Kunne ikke gemme upload-screenshot: {screenshot_error}")

        raise RuntimeError(
            f"Kunne ikke bekræfte bilaget {document.name!r}. "
            f"Trin: {step}. Forventet række: "
            f"{display_title!r} / {expected_file_name!r}. "
            f"Årsag: {error}"
        ) from error

    print(f"Bilag bekræftet: {display_title} / {expected_file_name}")

    return {
        "path": str(document),
        "file_name": document.name,
        "fasit_file_name": expected_file_name,
        "title": title,
        "display_title": display_title,
        "file_size": source_file_size,
        "file_list_validated": file_list_validated,
        "converted_to_pdf": requires_conversion,
    }


async def nyt_journalnotat(
    page: Page,
    session,
    *,
    documents: Collection[str | Path] | None = None,
    titel: str,
    sag: str,
    notattype: str,
    kilde: str,
    notat: str,
    haendelsesdato: str,
    haendelsestidspunkt: str,
    citizen_id: str,
    brevets_datering: str | None = None,
    opret_advis: bool = False,
    timeout: int = 20_000,
    bekraeft_foer_oprettelse: bool = False,
) -> dict[str, Any]:
    """Opretter et journalnotat via FASIT og læser kvitteringen for Udfør.

    Args:
        page, session:
            Eksisterende Playwright-fane og browsersession. Der skal
            allerede være logget ind i FASIT. Kalderen ejer sessionen.
        documents:
            Liste eller tuple med stier til originalfilerne. Hver sti
            kan være str eller Path. Brug en samling, også ved ét bilag.

            Ingen bilag: Udelad documents, eller brug None eller [].
            Ét bilag: documents=[Path("tests/test.msg")]
            To bilag: documents=[
                Path("tests/test.msg"),
                "tests/Robot test.pdf",
            ]

            Filerne skal eksistere og må ikke være tomme. Relative stier
            regnes fra programmets arbejdsmappe. Filerne behandles i
            listens eller tuplens rækkefølge.

            PDF vedhæftes direkte. Andre filendelser forsøges automatisk
            konverteret til PDF i FASIT. Send stien til fx test.msg, ikke
            til den PDF, FASIT danner. Konvertering er ikke et inputvalg.
        titel, sag, notattype, kilde, notat:
            Tekstværdierne fra journalformularen. Ved Sag må teksten
            være begyndelsen af den første valgmulighed; Notattype og
            Kilde skal matche den første valgmulighed præcist.
        haendelsesdato, haendelsestidspunkt:
            Dato som dd-mm-yyyy og tidspunkt som HH:MM.
        citizen_id:
            Borgerens FASIT-id, ikke CPR-nummer.
        brevets_datering:
            Valgfri dato som dd-mm-yyyy. None lader feltet stå urørt.
        opret_advis:
            True vælger Ja. False vælger Nej.
        timeout:
            Millisekunder for de trin, der bruger timeout, herunder
            ventetiden på gemmesvaret. Læsning af svarets JSON har sin
            egen ventetid med samme grænse.
        bekraeft_foer_oprettelse:
            Ved True stopper funktionen i debuggeren efter
            bilagsvalidering og kræver OPRET i terminalen før Udfør.

    Returns:
        journal_id:
            FASITs journalNoteId som UUID-tekst ved HTTP 200 med et
            gyldigt, ikke-nul UUID. Ellers None.
        reason:
            None ved gyldigt journal_id. Ellers en kort årsagskode:
            response_timeout, click_uncertain_no_response,
            response_unavailable, http_<statuskode>,
            response_body_timeout, response_body_unreadable,
            missing_journal_id eller invalid_journal_id.
        attachment_count:
            Antal bilag valideret i formularen før Udfør.
        attachments:
            Bilagsdetaljer i behandlingsrækkefølge. file_name er
            originalnavnet, fasit_file_name er navnet vist i formularen,
            og converted_to_pdf angiver, om konverteringsflowet blev
            brugt og den forventede PDF-række blev fundet. Gemmesvaret
            verificerer ikke de enkelte bilag efter oprettelsen.

    Fejl før gemmeforsøget, fx ugyldige input eller manglende bilagsrække,
    giver stadig en exception. Et uafklaret gemmeforsøg returneres med
    journal_id=None. Funktionen klikker ikke igen og ændrer ikke ATS.

    Ved journal_id=None må processen ikke automatisk oprette igen.
    Notatet kan være gemt, selv om kvitteringen ikke kom frem.
    Processen skal først afklare det via et læseopslag i journalen
    eller sende sagen til manuel kontrol.
    """
    if type(timeout) is not int or timeout <= 0:
        raise ValueError("timeout skal være et positivt heltal i millisekunder.")

    titel = _required_text(titel, "titel")
    sag = _required_text(sag, "sag")
    notattype = _required_text(notattype, "notattype")
    kilde = _required_text(kilde, "kilde")
    notat = _required_text(notat, "notat")
    citizen_id = _required_text(citizen_id, "citizen_id")

    validated_date = _validate_date(haendelsesdato, "haendelsesdato")
    if validated_date is None:
        raise ValueError("haendelsesdato skal angives.")

    haendelsestidspunkt = _validate_time(
        haendelsestidspunkt,
        "haendelsestidspunkt",
    )
    brevets_datering = _validate_date(brevets_datering, "brevets_datering")

    if not isinstance(opret_advis, bool):
        raise TypeError("opret_advis skal være True eller False.")

    document_paths = _normalise_documents(documents)

    await page.goto(
        JOURNAL_URL_TEMPLATE.format(citizen_id=citizen_id),
        wait_until="domcontentloaded",
        timeout=timeout,
    )
    await wait_for_page_ready(page)

    popup_closed = await _close_initial_popup(page, session, timeout)
    print(f"Indledende journal-popup lukket: {popup_closed}")

    await page.bring_to_front()
    await wait_for_page_ready(page)

    await _fill_and_validate(
        await _field(page, "Titel", timeout), titel, "Titel"
    )
    await _select_combobox(page, "Sag", sag, timeout, starts_with=True)
    await _select_combobox(page, "Notattype", notattype, timeout)
    await _select_combobox(page, "Kilde", kilde, timeout)
    await _fill_and_validate(
        await _field(page, "Notat", timeout), notat, "Notat"
    )
    await _fill_and_validate(
        await _field(page, "Hændelsesdato", timeout),
        validated_date,
        "Hændelsesdato",
    )
    await _fill_and_validate(
        await _field(page, "Hændelsestidspunkt", timeout),
        haendelsestidspunkt,
        "Hændelsestidspunkt",
    )

    if brevets_datering is not None:
        await _fill_and_validate(
            await _field(page, "Brevets datering", timeout),
            brevets_datering,
            "Brevets datering",
        )

    expected_advis = "Ja" if opret_advis else "Nej"
    advis = page.get_by_role("radio", name=expected_advis, exact=True)
    if not await advis.count():
        advis = page.get_by_label(expected_advis, exact=True)

    if not await advis.is_checked(timeout=timeout):
        await advis.check(timeout=timeout)
    await expect(advis).to_be_checked(timeout=timeout)

    attachments = []
    for document in document_paths:
        attachments.append(await _attach_document(page, document, timeout))

    await session.screenshot(
        page,
        "journalnotat_klar_til_oprettelse",
        always=True,
    )

    udfoer_knap = page.get_by_role("button", name="Udfør", exact=True)
    await expect(udfoer_knap).to_be_visible(timeout=timeout)
    await expect(udfoer_knap).to_be_enabled(timeout=timeout)

    if bekraeft_foer_oprettelse:
        breakpoint()
        try:
            svar = await asyncio.to_thread(
                input,
                "Skriv OPRET for at klikke på Udfør i FASIT: ",
            )
        except EOFError as error:
            raise RuntimeError(
                "Ingen godkendelse. Der blev ikke klikket på Udfør."
            ) from error

        if svar.strip() != "OPRET":
            raise RuntimeError(
                "Brugeren afbrød. Der blev ikke klikket på Udfør."
            )

    result: dict[str, Any] = {
        "journal_id": None,
        "reason": None,
        "attachment_count": len(attachments),
        "attachments": attachments,
    }

    # Lyt efter POST-svaret før klikket, så et hurtigt svar ikke overses.
    # Også fejlsvar skal matches, så de ikke ligner en timeout.
    click_uncertain = False
    try:
        async with page.expect_response(
            lambda response: (
                response.request.method == "POST"
                and response.url.partition("?")[0] == JOURNAL_CREATE_API_URL
            ),
            timeout=timeout,
        ) as response_info:
            try:
                await udfoer_knap.click(timeout=timeout)
            except PlaywrightError:
                # Klikket kan allerede være nået frem. Vent stadig på
                # kvitteringen i stedet for at prøve at klikke igen.
                click_uncertain = True

        response = await response_info.value
    except PlaywrightTimeoutError:
        result["reason"] = (
            "click_uncertain_no_response" if click_uncertain else "response_timeout"
        )
        return result
    except PlaywrightError:
        result["reason"] = "response_unavailable"
        return result

    if response.status != 200:
        result["reason"] = f"http_{response.status}"
        return result

    try:
        body = await asyncio.wait_for(
            response.json(),
            timeout=timeout / 1_000,
        )
    except TimeoutError:
        result["reason"] = "response_body_timeout"
        return result
    except (PlaywrightError, ValueError):
        result["reason"] = "response_body_unreadable"
        return result

    raw_id = body.get("journalNoteId") if isinstance(body, dict) else None
    if raw_id is None or raw_id == "":
        result["reason"] = "missing_journal_id"
        return result

    if not isinstance(raw_id, str):
        result["reason"] = "invalid_journal_id"
        return result

    try:
        journal_id = UUID(raw_id)
    except ValueError:
        result["reason"] = "invalid_journal_id"
        return result

    if journal_id.int == 0:
        result["reason"] = "invalid_journal_id"
        return result

    result["journal_id"] = str(journal_id)
    return result