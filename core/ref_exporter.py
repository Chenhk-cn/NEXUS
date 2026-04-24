"""Reference/citation export module.

Exports literature information from selected experimental datasets
to BibTeX or plain-text reference format.
"""

from typing import List, Dict


def _make_bib_key(authors: List[str], year: int) -> str:
    """Generate a BibTeX citation key from first author and year."""
    if not authors:
        return f"Unknown_{year}"
    first_author = authors[0].split(',')[0].split()[-1]
    first_author = ''.join(c for c in first_author if c.isalnum())
    return f"{first_author}{year}"


def _escape_bibtex(text: str) -> str:
    """Escape special characters for BibTeX."""
    if not text:
        return ''
    return text.replace('&', r'\&').replace('%', r'\%').replace('#', r'\#')


def _get_entry_type(item: Dict) -> str:
    """Determine BibTeX entry type from literature type."""
    lit_type = item.get('ai_lit_type', '').lower()
    if lit_type == 'conference':
        return 'inproceedings'
    elif lit_type == 'report':
        return 'techreport'
    elif lit_type == 'thesis':
        return 'phdthesis'
    elif lit_type == 'abstract':
        return 'misc'
    # Default: journal or unknown
    return 'article'


def generate_bibtex(datasets: List[Dict]) -> str:
    """Generate BibTeX entries from selected datasets.

    Args:
        datasets: List of dataset dicts with citation metadata.

    Returns:
        BibTeX string.
    """
    seen_keys = set()
    entries = []

    for item in datasets:
        authors = item.get('authors', [])
        year = item.get('year', 0)
        title = item.get('title', '')
        journal = item.get('journal', '')
        doi = item.get('doi', '')
        volume = item.get('ai_volume', '')
        pages = item.get('ai_pages', '')
        publisher = item.get('ai_publisher', '')
        conference = item.get('ai_conference', '')
        report_number = item.get('ai_report_number', '')
        institution = item.get('ai_institution', '')
        ai_enriched = item.get('ai_enriched', False)
        ai_confidence = item.get('ai_confidence', '')
        reference = item.get('reference', '')
        doi_unverified = item.get('doi_unverified', '')

        # Deduplicate by (first_author, year)
        key = _make_bib_key(authors, year)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        entry_type = _get_entry_type(item)
        lines = [f"@{entry_type}{{{key},"]

        if authors:
            author_str = ' and '.join(authors)
            lines.append(f"  author = {{{_escape_bibtex(author_str)}}},")

        if title:
            lines.append(f"  title = {{{{{_escape_bibtex(title)}}}}},")

        if entry_type == 'article' and journal:
            lines.append(f"  journal = {{{_escape_bibtex(journal)}}},")
        elif entry_type == 'inproceedings' and conference:
            lines.append(f"  booktitle = {{{_escape_bibtex(conference)}}},")
        elif entry_type == 'techreport':
            if institution:
                lines.append(f"  institution = {{{_escape_bibtex(institution)}}},")
            if report_number:
                lines.append(f"  number = {{{_escape_bibtex(report_number)}}},")

        if year:
            lines.append(f"  year = {{{year}}},")

        if volume:
            lines.append(f"  volume = {{{volume}}},")
        if pages:
            lines.append(f"  pages = {{{pages}}},")
        if publisher:
            lines.append(f"  publisher = {{{_escape_bibtex(publisher)}}},")

        if doi:
            lines.append(f"  doi = {{{doi}}},")
            if ai_enriched:
                conf_label = {'high': 'high', 'medium': 'medium', 'low': 'low'}.get(
                    ai_confidence, 'unknown')
                lines.append(
                    f"  note = {{DOI verified via Crossref, AI-assisted search, "
                    f"confidence: {conf_label}}},"
                )
        elif doi_unverified:
            conf_label = {'high': 'high', 'medium': 'medium', 'low': 'low'}.get(
                ai_confidence, 'unknown')
            lines.append(
                f"  note = {{AI-suggested DOI (unverified): {doi_unverified}, "
                f"confidence: {conf_label}}},"
            )
        elif reference and reference != f"EXFOR Entry: {item.get('id', '')}":
            lines.append(f"  note = {{{_escape_bibtex(reference)}}},")

        lines.append("}")
        entries.append('\n'.join(lines))

    return '\n\n'.join(entries)


def generate_txt(datasets: List[Dict]) -> str:
    """Generate plain-text reference list from selected datasets.

    Args:
        datasets: List of dataset dicts.

    Returns:
        Plain-text reference string.
    """
    seen_keys = set()
    lines = []
    idx = 1

    for item in datasets:
        authors = item.get('authors', [])
        year = item.get('year', 0)
        title = item.get('title', '')
        journal = item.get('journal', '')
        doi = item.get('doi', '')
        volume = item.get('ai_volume', '')
        pages = item.get('ai_pages', '')
        conference = item.get('ai_conference', '')
        report_number = item.get('ai_report_number', '')
        institution = item.get('ai_institution', '')
        reference = item.get('reference', '')
        doi_unverified = item.get('doi_unverified', '')
        lit_type = item.get('ai_lit_type', '')

        # Deduplicate
        key = _make_bib_key(authors, year)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        parts = []

        # Authors
        if authors:
            parts.append(', '.join(authors))

        # Title
        if title:
            parts.append(f'"{title}"')

        # Publication info based on type
        if lit_type == 'conference' and conference:
            parts.append(conference)
        elif lit_type == 'report':
            pub_parts = []
            if institution:
                pub_parts.append(institution)
            if report_number:
                pub_parts.append(f"Report {report_number}")
            if pub_parts:
                parts.append(', '.join(pub_parts))
        elif journal:
            j_parts = [journal]
            if volume:
                j_parts.append(f"vol.{volume}")
            if pages:
                j_parts.append(f"pp.{pages}")
            parts.append(', '.join(j_parts))

        if year:
            parts.append(str(year))

        # DOI
        if doi:
            parts.append(f"DOI: {doi}")
        elif doi_unverified:
            parts.append(f"AI-suggested DOI (unverified): {doi_unverified}")
        elif reference and reference != f"EXFOR Entry: {item.get('id', '')}":
            parts.append(reference)

        lines.append(f"[{idx}] {' '.join(parts)}")
        idx += 1

    return '\n'.join(lines)
