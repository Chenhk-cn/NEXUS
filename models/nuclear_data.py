"""Nuclear data result models."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NuclearDataSet:
    """A single dataset of nuclear data (experimental or evaluated).

    Stores raw data in original units; all unit conversion is done
    at the view layer using core.unit_converter.
    """
    data_id: str
    source: str  # "exfor" or "endf"
    target: str = ''
    reaction: str = ''
    quantity: str = ''
    library: str = ''
    eval_group: str = ''

    # Metadata
    year: int = 0
    authors: list = field(default_factory=list)
    title: str = ''
    journal: str = ''
    doi: str = ''
    reference: str = ''

    # Data range
    e_min: float = 0
    e_max: float = 0
    num_points: int = 0

    # Raw data (original units from API)
    energies: list = field(default_factory=list)
    d_energies: list = field(default_factory=list)
    cross_sections: list = field(default_factory=list)
    d_cross_sections: list = field(default_factory=list)
    energy_unit: str = 'MeV'
    cross_section_unit: str = 'mb'

    # ENDF-specific fields
    pen_sect_id: str = ''
    sect_id: str = ''
    is_evaluated: bool = False
    datatable: dict = field(default_factory=dict)

    # UI state
    selected: bool = False
    data_loaded: bool = False

    @classmethod
    def from_api_result(cls, data: dict, source: str = 'exfor') -> 'NuclearDataSet':
        """Create a NuclearDataSet from API result dict."""
        data_id = str(data.get('id', data.get('dataset_id', '')))

        return cls(
            data_id=data_id,
            source=source,
            target=data.get('target', ''),
            reaction=data.get('reaction', ''),
            quantity=data.get('quantity', ''),
            library=data.get('library', ''),
            eval_group=data.get('eval_group', ''),
            year=data.get('year', 0) or 0,
            authors=data.get('authors', []),
            title=data.get('title', ''),
            journal=data.get('journal', ''),
            doi=data.get('doi', ''),
            reference=data.get('reference', ''),
            e_min=data.get('e_min', 0) or 0,
            e_max=data.get('e_max', 0) or 0,
            num_points=data.get('num_points', data.get('points', 0)) or 0,
            pen_sect_id=data.get('pen_sect_id', ''),
            sect_id=data.get('sect_id', data.get('dataset_id', '')),
            is_evaluated=data.get('is_evaluated', source == 'endf'),
            datatable=data.get('datatable', {}),
        )

    def has_data(self) -> bool:
        """Check if this dataset has actual data points."""
        return bool(self.energies and self.cross_sections)

    def has_endf_reference(self) -> bool:
        """Check if this dataset has ENDF data that can be fetched."""
        return bool(self.pen_sect_id or self.sect_id)

    def to_tabulated_dict(self) -> dict:
        """Convert to the tabulated dict format used by plot manager."""
        return {
            'energies': self.energies,
            'd_energies': self.d_energies,
            'cross_sections': self.cross_sections,
            'd_cross_sections': self.d_cross_sections,
            'energy_unit': self.energy_unit,
            'cross_section_unit': self.cross_section_unit,
        }

    def to_data_dict(self) -> dict:
        """Convert to the data dict format used by plot manager (metadata)."""
        return {
            'year': self.year,
            'authors': self.authors,
            'library': self.library,
            'title': self.title,
            'journal': self.journal,
            'doi': self.doi,
            'e_min': self.e_min,
            'e_max': self.e_max,
            'num_points': self.num_points,
            'is_evaluated': self.is_evaluated,
            'eval_group': self.eval_group,
        }

    def to_plot_format(self) -> dict:
        """Convert to the format expected by PlotManager.update_plot()."""
        return {
            'data': self.to_data_dict(),
            'tabulated': self.to_tabulated_dict(),
            'selected': self.selected,
        }


@dataclass
class CustomData:
    """User-entered custom data for plotting."""
    label: str = 'Custom'
    energies: list = field(default_factory=list)
    d_energies: list = field(default_factory=list)
    cross_sections: list = field(default_factory=list)
    d_cross_sections: list = field(default_factory=list)
    energy_unit: str = 'MeV'
    cross_section_unit: str = 'mb'

    def to_plot_format(self) -> dict:
        return {
            'energies': self.energies,
            'd_energies': self.d_energies,
            'cross_sections': self.cross_sections,
            'd_cross_sections': self.d_cross_sections,
            'energy_unit': self.energy_unit,
            'cross_section_unit': self.cross_section_unit,
            'label': self.label,
        }
