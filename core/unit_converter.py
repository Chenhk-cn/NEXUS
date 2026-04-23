"""
Unified unit conversion module.

All unit conversions throughout the application should use this module
instead of inline conversion logic.
"""

# Cross-section unit factors: value * factor = mb (millibarns)
CROSS_SECTION_TO_MB = {
    'b': 1000,
    'mb': 1,
    'ub': 0.001,
    'nb': 1e-6,
}

# Energy unit factors: value * factor = MeV
ENERGY_TO_MEV = {
    'eV': 1e-6,
    'keV': 0.001,
    'MeV': 1,
}

# Reverse mappings
CROSS_SECTION_FROM_MB = {unit: 1 / factor for unit, factor in CROSS_SECTION_TO_MB.items()}
ENERGY_FROM_MEV = {unit: 1 / factor for unit, factor in ENERGY_TO_MEV.items()}

# Unit aliases (µb is also written as ub)
CS_UNIT_ALIASES = {'\u00b5b': 'ub', 'μb': 'ub'}


def normalize_cs_unit(unit: str) -> str:
    """Normalize cross-section unit name (handle µb/μb -> ub)."""
    return CS_UNIT_ALIASES.get(unit, unit)


def convert_cross_section(values, from_unit: str, to_unit: str):
    """Convert cross-section values between units.

    Args:
        values: Iterable of numeric values (may contain None/'None'/'' which are skipped).
        from_unit: Source unit (b, mb, ub, nb).
        to_unit: Target unit (b, mb, ub, nb).

    Returns:
        List of converted float values, or None if input is None.
    """
    if values is None:
        return None

    from_unit = normalize_cs_unit(from_unit)
    to_unit = normalize_cs_unit(to_unit)

    to_mb = CROSS_SECTION_TO_MB.get(from_unit, 1)
    from_mb = CROSS_SECTION_FROM_MB.get(to_unit, 1)
    factor = to_mb * from_mb

    result = []
    for v in values:
        if v is None or v == 'None' or v == '':
            continue
        try:
            result.append(float(v) * factor)
        except (ValueError, TypeError):
            continue
    return result if result else None


def convert_energy(values, from_unit: str, to_unit: str):
    """Convert energy values between units.

    Args:
        values: Iterable of numeric values.
        from_unit: Source unit (eV, keV, MeV).
        to_unit: Target unit (eV, keV, MeV).

    Returns:
        List of converted float values, or None if input is None.
    """
    if values is None:
        return None

    to_mev = ENERGY_TO_MEV.get(from_unit, 1)
    from_mev = ENERGY_FROM_MEV.get(to_unit, 1)
    factor = to_mev * from_mev

    result = []
    for v in values:
        if v is None or v == 'None' or v == '':
            continue
        try:
            result.append(float(v) * factor)
        except (ValueError, TypeError):
            continue
    return result if result else None


def convert_cross_section_to_mb(values, from_unit: str):
    """Convert cross-section values to mb (internal unit)."""
    return convert_cross_section(values, from_unit, 'mb')


def convert_energy_to_mev(values, from_unit: str):
    """Convert energy values to MeV (internal unit)."""
    return convert_energy(values, from_unit, 'MeV')


def get_conversion_factor_cross_section(from_unit: str, to_unit: str) -> float:
    """Get the numeric conversion factor for cross-section units."""
    from_unit = normalize_cs_unit(from_unit)
    to_unit = normalize_cs_unit(to_unit)
    to_mb = CROSS_SECTION_TO_MB.get(from_unit, 1)
    from_mb = CROSS_SECTION_FROM_MB.get(to_unit, 1)
    return to_mb * from_mb


def get_conversion_factor_energy(from_unit: str, to_unit: str) -> float:
    """Get the numeric conversion factor for energy units."""
    to_mev = ENERGY_TO_MEV.get(from_unit, 1)
    from_mev = ENERGY_FROM_MEV.get(to_unit, 1)
    return to_mev * from_mev
