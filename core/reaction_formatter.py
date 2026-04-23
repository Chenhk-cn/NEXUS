"""Nuclear reaction label formatter with superscript nuclide notation."""

import re

# Unicode superscript digit mapping
_SUPERSCRIPT = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')

# Periodic table: symbol → atomic number (Z)
_ELEMENT_Z = {
    'n': 0, 'H': 1, 'He': 2, 'Li': 3, 'Be': 4, 'B': 5, 'C': 6, 'N': 7,
    'O': 8, 'F': 9, 'Ne': 10, 'Na': 11, 'Mg': 12, 'Al': 13, 'Si': 14,
    'P': 15, 'S': 16, 'Cl': 17, 'Ar': 18, 'K': 19, 'Ca': 20, 'Sc': 21,
    'Ti': 22, 'V': 23, 'Cr': 24, 'Mn': 25, 'Fe': 26, 'Co': 27, 'Ni': 28,
    'Cu': 29, 'Zn': 30, 'Ga': 31, 'Ge': 32, 'As': 33, 'Se': 34, 'Br': 35,
    'Kr': 36, 'Rb': 37, 'Sr': 38, 'Y': 39, 'Zr': 40, 'Nb': 41, 'Mo': 42,
    'Tc': 43, 'Ru': 44, 'Rh': 45, 'Pd': 46, 'Ag': 47, 'Cd': 48, 'In': 49,
    'Sn': 50, 'Sb': 51, 'Te': 52, 'I': 53, 'Xe': 54, 'Cs': 55, 'Ba': 56,
    'La': 57, 'Ce': 58, 'Pr': 59, 'Nd': 60, 'Pm': 61, 'Sm': 62, 'Eu': 63,
    'Gd': 64, 'Tb': 65, 'Dy': 66, 'Ho': 67, 'Er': 68, 'Tm': 69, 'Yb': 70,
    'Lu': 71, 'Hf': 72, 'Ta': 73, 'W': 74, 'Re': 75, 'Os': 76, 'Ir': 77,
    'Pt': 78, 'Au': 79, 'Hg': 80, 'Tl': 81, 'Pb': 82, 'Bi': 83, 'Po': 84,
    'At': 85, 'Rn': 86, 'Fr': 87, 'Ra': 88, 'Ac': 89, 'Th': 90, 'Pa': 91,
    'U': 92, 'Np': 93, 'Pu': 94, 'Am': 95, 'Cm': 96, 'Bk': 97, 'Cf': 98,
    'Es': 99, 'Fm': 100, 'Md': 101, 'No': 102, 'Lr': 103, 'Rf': 104,
    'Db': 105, 'Sg': 106, 'Bh': 107, 'Hs': 108, 'Mt': 109, 'Ds': 110,
    'Rg': 111, 'Cn': 112, 'Nh': 113, 'Fl': 114, 'Mc': 115, 'Lv': 116,
    'Ts': 117, 'Og': 118,
}

# Reverse lookup: Z → symbol
_Z_ELEMENT = {z: sym for sym, z in _ELEMENT_Z.items()}

# Outgoing particle definitions: (ΔZ, ΔA)
_PARTICLES = {
    'n': (0, 1),       # neutron
    'p': (1, 1),       # proton
    'd': (1, 2),       # deuteron
    't': (1, 3),       # triton
    '3he': (2, 3),     # helium-3
    'a': (2, 4),       # alpha
    'alpha': (2, 4),   # alpha (alias)
    'g': (0, 0),       # gamma (no mass/charge change)
}


def _to_superscript(n: int) -> str:
    """Convert an integer to Unicode superscript string."""
    return str(n).translate(_SUPERSCRIPT)


def parse_nuclide(target_str: str):
    """Parse a nuclide string into (element_symbol, mass_number, Z).

    Supported formats:
        "Fe56", "Fe-56", "56Fe", "Fe_56"
    Returns (element, A, Z) or (original_str, 0, 0) if parsing fails.
    """
    s = target_str.strip()

    # Try "Element-A" or "ElementA" format (e.g., "Fe56", "Fe-56", "U-235")
    m = re.match(r'^([A-Za-z]{1,2})[-_]?(\d+)$', s)
    if m:
        element, A = m.group(1).capitalize(), int(m.group(2))
        Z = _ELEMENT_Z.get(element, 0)
        return element, A, Z

    # Try "A-Element" format (e.g., "56Fe", "235U")
    m = re.match(r'^(\d+)[-_]?([A-Za-z]{1,2})$', s)
    if m:
        A, element = int(m.group(1)), m.group(2).capitalize()
        Z = _ELEMENT_Z.get(element, 0)
        return element, A, Z

    return s, 0, 0


def format_nuclide(target_str: str) -> str:
    """Format a nuclide string with superscript mass number.

    Examples:
        "Fe56" → "⁵⁶Fe", "U235" → "²³⁵U", "Al27" → "²⁷Al"
    """
    element, A, _ = parse_nuclide(target_str)
    if A > 0:
        return f"{_to_superscript(A)}{element}"
    return target_str


def compute_product_nuclide(element: str, mass_number: int, reaction: str) -> str:
    """Compute the product nuclide of a nuclear reaction.

    Uses conservation of mass number (A) and atomic number (Z).
    The reaction string is the outgoing part (after comma), e.g. "p", "2n", "alpha".

    Returns the product nuclide in superscript notation (e.g., "⁵⁶Mn"),
    or empty string if the product cannot be determined.
    """
    Z_target = _ELEMENT_Z.get(element, 0)
    A_target = mass_number

    if Z_target == 0 or A_target == 0:
        return ''

    # Incoming particle is always neutron (n) in EXFOR context
    # A_product = A_target + 1 - sum(outgoing A)
    # Z_product = Z_target + 0 - sum(outgoing Z)
    A_product = A_target + 1  # incoming neutron
    Z_product = Z_target      # incoming neutron has Z=0

    # Parse outgoing particles from reaction string
    reaction_lower = reaction.strip().lower()

    # Remove leading "n," — the incoming neutron part
    if reaction_lower.startswith('n,'):
        reaction_lower = reaction_lower[2:].strip()
    elif reaction_lower.startswith('n'):
        # Could be "n,g" or just "n" (elastic)
        if len(reaction_lower) > 1 and reaction_lower[1] in ',_':
            reaction_lower = reaction_lower[2:].strip()
        else:
            # Elastic scattering: n + target → n + target
            return format_nuclide(f"{element}{A_target}")

    if not reaction_lower:
        return ''

    # Handle fission
    if reaction_lower in ('f', 'fission'):
        return ''

    # Parse outgoing: could be "2n", "p", "alpha", "n,p", etc.
    outgoing_parts = re.split(r'[,+]', reaction_lower)

    for part in outgoing_parts:
        part = part.strip()
        if not part:
            continue

        # Check for multiplicity prefix like "2n", "3n"
        m = re.match(r'^(\d+)([a-z]+)$', part)
        if m:
            count = int(m.group(1))
            particle = m.group(2)
        else:
            count = 1
            particle = part

        # Special: gamma
        if particle in ('g', 'gamma', 'γ'):
            continue  # gamma doesn't change A or Z

        # Handle "he3"
        if particle == 'he3':
            particle = '3he'

        if particle in _PARTICLES:
            dz, da = _PARTICLES[particle]
            Z_product -= count * dz
            A_product -= count * da
        else:
            # Unknown particle, can't compute product
            return ''

    if Z_product <= 0 or A_product <= 0 or Z_product > A_product:
        return ''

    product_element = _Z_ELEMENT.get(Z_product, '')
    if not product_element:
        return ''

    return f"{_to_superscript(A_product)}{product_element}"


def format_reaction_label(target_str: str, reaction_str: str,
                          library: str = '') -> str:
    """Generate a formatted reaction label for plot legends.

    Examples:
        format_reaction_label("Fe56", "n,p", "ENDF/B-VIII.1")
        → "⁵⁶Fe(n,p)⁵⁶Mn — ENDF/B-VIII.1"

        format_reaction_label("U235", "n,f", "JENDL-5")
        → "²³⁵U(n,f) — JENDL-5"

        format_reaction_label("Al27", "n,2n", "")
        → "²⁷Al(n,2n)²⁶Al"
    """
    element, A, Z = parse_nuclide(target_str)

    # Format target with superscript
    if A > 0:
        target_fmt = f"{_to_superscript(A)}{element}"
    else:
        target_fmt = target_str

    # Normalize reaction string: ensure "n," prefix if missing
    rxn = reaction_str.strip()
    rxn_lower = rxn.lower()
    if rxn_lower and not rxn_lower.startswith('n') and not rxn_lower.startswith('('):
        rxn = f"n,{rxn}"

    # Beautify reaction symbols for display
    rxn_display = rxn
    _beautify = {'g': 'γ', 'gamma': 'γ', 'alpha': 'α', 'a': 'α', 'd': 'd', 't': 't'}
    parts = rxn_display.split(',')
    for i, part in enumerate(parts):
        part_stripped = part.strip()
        # Handle multiplicity prefix like "2n", "3n"
        m = re.match(r'^(\d+)([a-z]+)$', part_stripped, re.IGNORECASE)
        if m:
            prefix, particle = m.group(1), m.group(2).lower()
            if particle in _beautify:
                parts[i] = f"{prefix}{_beautify[particle]}"
        else:
            if part_stripped.lower() in _beautify:
                parts[i] = _beautify[part_stripped.lower()]
    rxn_display = ','.join(parts)

    # Compute product
    product = ''
    if A > 0 and Z > 0:
        product = compute_product_nuclide(element, A, rxn)

    # Build reaction expression
    if product:
        label = f"{target_fmt}({rxn_display}){product}"
    else:
        label = f"{target_fmt}({rxn_display})"

    # Append library if present
    if library:
        label = f"{label} — {library}"

    return label
