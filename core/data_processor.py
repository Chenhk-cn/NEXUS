"""
Data processing module.

Handles parsing, normalization, and deduplication of EXFOR and ENDF data.
"""

from core.unit_converter import convert_cross_section_to_mb, convert_energy_to_mev


def parse_exfor_datatable(datatable: dict, convert_cs_to_mb: bool = True) -> dict:
    """Parse an EXFOR datatable into a normalized tabulated data dict.

    Args:
        datatable: Raw datatable dict from API with keys like 'en_inc', 'data', etc.
        convert_cs_to_mb: If True, convert cross-section from barns to mb.

    Returns:
        Dict with keys: energies, d_energies, cross_sections, d_cross_sections,
                        energy_unit, cross_section_unit.
    """
    if not datatable:
        return {}

    # Parse energies
    en_inc = datatable.get('en_inc', [])
    energies = _safe_float_list(en_inc)

    # Parse energy errors
    den_inc = datatable.get('den_inc', [])
    d_energies = _safe_float_list(den_inc) if den_inc else []
    if not d_energies and energies:
        d_energies = [e * 0.05 for e in energies]

    # Parse cross-sections
    data_cs = datatable.get('data', [])
    cs_unit = 'mb' if convert_cs_to_mb else 'b'
    if convert_cs_to_mb and data_cs:
        cross_sections = _convert_cs_values(data_cs, to_mb=True)
    else:
        cross_sections = _safe_float_list(data_cs)

    # Parse cross-section errors
    ddata = datatable.get('ddata', [])
    if ddata:
        if convert_cs_to_mb:
            d_cross_sections = _convert_cs_values(ddata, to_mb=True)
        else:
            d_cross_sections = _safe_float_list(ddata)
    else:
        d_cross_sections = []
    if not d_cross_sections and cross_sections:
        d_cross_sections = [s * 0.1 for s in cross_sections]

    return {
        'energies': energies,
        'd_energies': d_energies,
        'cross_sections': cross_sections,
        'd_cross_sections': d_cross_sections,
        'energy_unit': 'MeV',
        'cross_section_unit': cs_unit,
    }


def parse_endf_response(endf_data: dict) -> dict:
    """Parse ENDF detailed data response from e4sig API.

    Args:
        endf_data: Response dict from get_endf_data() with 'energies', 'cross_sections', etc.

    Returns:
        Normalized tabulated data dict.
    """
    energies = endf_data.get('energies', [])
    cross_sections = endf_data.get('cross_sections', [])
    d_energies = endf_data.get('d_energies', [])
    d_cross_sections = endf_data.get('d_cross_sections', [])

    if not energies or not cross_sections:
        return {}

    return {
        'energies': _safe_float_list(energies),
        'd_energies': _safe_float_list(d_energies) if d_energies else [],
        'cross_sections': _safe_float_list(cross_sections),
        'd_cross_sections': _safe_float_list(d_cross_sections) if d_cross_sections else [],
        'energy_unit': 'eV',
        'cross_section_unit': 'b',
    }


def merge_results_by_author_year(results: list) -> list:
    """Deduplicate results by author+year combination.

    If multiple entries share the same first author and year,
    keep the one with the most data points.
    """
    if not results:
        return results

    seen = {}
    for item in results:
        authors = item.get('authors', [])
        year = item.get('year', '')
        key = (authors[0] if authors else '', year)

        if key in seen:
            existing_pts = seen[key].get('num_points', 0) or 0
            current_pts = item.get('num_points', 0) or 0
            if current_pts > existing_pts:
                seen[key] = item
        else:
            seen[key] = item

    return list(seen.values())


def _safe_float_list(values) -> list:
    """Convert a list of values to floats, skipping invalid entries."""
    result = []
    if not values:
        return result
    for v in values:
        if v is None or v == 'None' or v == '':
            continue
        try:
            result.append(float(v))
        except (ValueError, TypeError):
            continue
    return result


def _convert_cs_values(values, to_mb: bool = True) -> list:
    """Convert cross-section values from barns to mb or vice versa."""
    factor = 1000 if to_mb else 0.001
    result = []
    for v in values:
        if v is None or v == 'None' or v == '':
            continue
        try:
            result.append(float(v) * factor)
        except (ValueError, TypeError):
            continue
    return result
