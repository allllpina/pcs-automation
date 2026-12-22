from app.models.ai_analysis import AIAnalysis


def validate_evidence_references(
    analysis: AIAnalysis,
    extracted_data: dict,
) -> None:
    pages = extracted_data.get("pages") or []
    forms = extracted_data.get("forms") or []

    available_pages = {page["url"]: page for page in pages if page.get("url")}

    def validate_reference(reference) -> None:
        page = available_pages.get(reference.page_url)

        if page is None:
            raise ValueError(f"AI referenced an unknown page: {reference.page_url}")

        if reference.form_index is not None:
            if reference.form_index >= len(forms):
                raise ValueError(
                    f"AI referenced an unknown form index: {reference.form_index}"
                )

            form = forms[reference.form_index]

            if form.get("page_url") != reference.page_url:
                raise ValueError(
                    "Evidence form does not belong to the referenced page."
                )

        if reference.excerpt:
            page_text = page.get("text") or ""

            if reference.excerpt not in page_text:
                raise ValueError(
                    "AI evidence excerpt was not found in extracted page text."
                )

    references = list(analysis.evidence)

    for form in analysis.form_assessments:
        references.extend(form.evidence)

    for gap in analysis.digital_gaps:
        references.extend(gap.evidence)

    for reference in references:
        validate_reference(reference)
