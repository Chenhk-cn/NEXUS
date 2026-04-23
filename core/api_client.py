"""
Singleton API client for IAEA EXFOR and ENDF databases.

Based on IAEA Data Explorer API: https://nds.iaea.org/dataexplorer/api/
All components should use ApiClient.instance() instead of creating new instances.
"""
import warnings
warnings.filterwarnings('ignore', category=Warning)

import requests
import re
from typing import List, Dict, Tuple
from urllib.parse import quote


class ApiClient:
    """Singleton API client for EXFOR/ENDF data access."""

    _instance = None

    BASE_URL = "https://nds.iaea.org/dataexplorer/api"

    @classmethod
    def instance(cls):
        """Get the singleton API client instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        self._cache = {}
        self._cache_enabled = True

    # ── EXFOR Experimental Data ────────────────────────────────────────

    def search(self, target: str, reaction: str, quantity: str,
               page: int = 1, max_results: int = 100,
               include_table: bool = False) -> Dict:
        """Search EXFOR experimental data.

        Args:
            target: Target nucleus (e.g. "Fe56", "U235")
            reaction: Reaction type (e.g. "n,p", "n,2n")
            quantity: Physical quantity (e.g. "SIG")
            page: Page number
            max_results: Max results
            include_table: Whether to include datatable in results

        Returns:
            Dict with 'results', 'total', 'page' keys.
        """
        elem, mass = self._parse_target(target)
        reaction_clean = reaction.strip()

        params = {
            'target_elem': elem,
            'target_mass': mass,
            'reaction': reaction_clean,
            'quantity': quantity.upper(),
            'page': page,
            'table': 'true' if include_table else 'false',
        }

        try:
            url = f"{self.BASE_URL}/reactions/xs"
            response = self.session.get(url, params=params, timeout=120)

            if response.status_code == 200:
                main_results = response.json()
                main_parsed = self._parse_search_results(main_results, include_table)

                fallback_result = self._search_x4list_fallback(
                    target, reaction_clean, quantity.upper(), page, include_table)

                merged = self._merge_results_by_author_year(
                    main_parsed.get('results', []),
                    fallback_result.get('results', []),
                )

                return {
                    'results': merged,
                    'total': len(merged),
                    'page': page,
                    'total_pages': 1,
                }

            elif response.status_code == 500:
                return self._search_x4list_fallback(
                    target, reaction_clean, quantity.upper(), page, include_table)
            else:
                return {'results': [], 'total': 0, 'page': page,
                        'error': f"HTTP {response.status_code}"}

        except requests.exceptions.Timeout:
            return {'results': [], 'total': 0, 'page': page, 'error': "请求超时"}
        except requests.exceptions.ConnectionError:
            return {'results': [], 'total': 0, 'page': page, 'error': "连接失败"}
        except Exception as e:
            return {'results': [], 'total': 0, 'page': page, 'error': str(e)}

    def _fetch_metadata_from_api(self, entry_id: str) -> Dict:
        """Fetch full metadata (title, authors, DOI) for an EXFOR entry."""
        main_entry = entry_id.split('.')[0].split('-')[0]

        # Check cache
        cache_key = f'meta_{main_entry}'
        if self._cache_enabled and cache_key in self._cache:
            return self._cache[cache_key]

        try:
            url = f"{self.BASE_URL}/exfor/entry/{main_entry}/bib"
            response = self.session.get(url, timeout=30)

            if response.status_code != 200:
                return {}

            data = response.json()
            bib_info = {}

            if 'title' in data:
                bib_info['title'] = data['title']

            if 'authors' in data:
                authors = [a.get('name', '') for a in data['authors'] if a.get('name')]
                if authors:
                    bib_info['authors'] = authors

            if 'references' in data and data['references']:
                ref = data['references'][0]
                if 'publication_year' in ref:
                    try:
                        bib_info['year'] = int(ref['publication_year'])
                    except (ValueError, TypeError):
                        pass
                if ref.get('doi'):
                    bib_info['doi'] = ref['doi']
                if 'free_txt' in ref and ref['free_txt']:
                    bib_info['reference'] = ref['free_txt'][0].strip()
                if 'x4_code' in ref:
                    x4_code = ref['x4_code']
                    ref_match = re.search(r'\(([JWCBRC]),([^,]+)', x4_code)
                    if ref_match:
                        bib_info['journal'] = ref_match.group(2).strip()

            if self._cache_enabled:
                self._cache[cache_key] = bib_info
            return bib_info

        except Exception:
            return {}

    def _search_x4list_fallback(self, target: str, reaction: str, quantity: str,
                                 page: int = 1, include_table: bool = False) -> Dict:
        """Fallback search using x4list API (for light elements etc.)."""
        elem, mass = self._parse_target(target)

        element_to_z = {
            'H': 1, 'He': 2, 'Li': 3, 'Be': 4, 'B': 5, 'C': 6, 'N': 7, 'O': 8,
            'F': 9, 'Ne': 10,
        }

        if mass > 0 and elem in element_to_z:
            z = element_to_z[elem]
            target_format = f"{z}-{elem}-{mass}"
        elif mass > 0:
            target_format = f"{elem}-{mass}"
        else:
            target_format = elem

        try:
            url = "https://www-nds.iaea.org/exfor/x4list"
            params = {
                'Target': target_format,
                'Reaction': reaction.upper(),
                'Quantity': quantity,
                'xml': 'true',
            }
            response = self.session.get(url, params=params, timeout=60)

            if response.status_code == 200:
                return self._parse_x4list_xml_results(response.text, include_table)
            else:
                return {'results': [], 'total': 0, 'page': page}

        except Exception as e:
            return {'results': [], 'total': 0, 'page': page, 'error': str(e)}

    # ── ENDF Evaluated Data ────────────────────────────────────────────

    def search_evaluated(self, target: str, reaction: str, quantity: str = 'SIG',
                         library: str = 'ENDF') -> Dict:
        """Search ENDF evaluated data.

        Args:
            target: Target nucleus
            reaction: Reaction type
            quantity: Physical quantity
            library: Evaluation library name

        Returns:
            Dict with 'results', 'total' keys.
        """
        elem, mass = self._parse_target(target)
        target_str = f"{elem.capitalize()}-{mass}" if mass > 0 else elem.capitalize()

        params = {
            'Target': target_str,
            'Reaction': reaction.upper(),
            'Quantity': quantity.upper(),
            'json': 'true',
        }

        if library and library != 'ENDF':
            lib_name = library.split('-')[0] if '-' in library else library
            if lib_name:
                params['Library'] = lib_name

        try:
            url = "https://www-nds.iaea.org/exfor/e4list"
            response = self.session.get(url, params=params, timeout=60)

            if response.status_code == 200:
                data = response.json()
                return self._parse_endf_results(data, library)
            else:
                return {'results': [], 'total': 0, 'error': f"HTTP {response.status_code}"}
        except Exception as e:
            return {'results': [], 'total': 0, 'error': str(e)}

    def get_endf_data(self, pen_sect_id: str = None, sect_id: str = None) -> Dict:
        """Fetch detailed ENDF data points via e4sig API.

        Args:
            pen_sect_id: Processed section ID (preferred)
            sect_id: Raw section ID

        Returns:
            Dict with 'energies', 'cross_sections', 'd_energies', 'd_cross_sections'.
            Energy unit: eV, cross-section unit: b.
        """
        if not pen_sect_id and not sect_id:
            return {'energies': [], 'cross_sections': [], 'd_energies': [], 'd_cross_sections': []}

        # Check cache
        cache_key = f'endf_{pen_sect_id or sect_id}'
        if self._cache_enabled and cache_key in self._cache:
            return self._cache[cache_key]

        try:
            if pen_sect_id:
                params = {'PenSectID': pen_sect_id, 'json': 'true'}
            else:
                params = {'SectID': sect_id, 'json': 'true'}

            url = "https://www-nds.iaea.org/exfor/e4sig"
            response = self.session.get(url, params=params, timeout=60)

            if response.status_code == 200:
                data = response.json()
                result = self._parse_endf_data(data)
                if self._cache_enabled:
                    self._cache[cache_key] = result
                return result
            else:
                return {'energies': [], 'cross_sections': [], 'd_energies': [], 'd_cross_sections': []}
        except Exception:
            return {'energies': [], 'cross_sections': [], 'd_energies': [], 'd_cross_sections': []}

    def batch_search_evaluated(self, reactions: List[Dict], library: str = 'ENDF') -> Dict:
        """Batch search evaluated data for multiple reactions.

        Args:
            reactions: List of {'target', 'reaction', 'quantity'} dicts.
            library: Evaluation library name.

        Returns:
            Dict with 'results', 'total', 'errors', 'library' keys.
        """
        all_results = []
        errors = []

        lib_name = library.split('-')[0] if '-' in library else library
        lib_version = library.split('-')[1] if '-' in library else ''

        for reaction in reactions:
            target = reaction.get('target', '')
            reaction_str = reaction.get('reaction', '')
            quantity = reaction.get('quantity', 'SIG')

            if '*' in reaction_str:
                result = self._search_with_wildcard(target, reaction_str, quantity, library)
            else:
                result = self.search_evaluated(target, reaction_str, quantity, library)

            if 'error' in result and not result.get('results'):
                errors.append(f"{target}({reaction_str}): {result.get('error')}")
            else:
                filtered_items = []
                for item in result.get('results', []):
                    result_lib = item.get('library', '')
                    if lib_name and lib_version:
                        if result_lib == library or result_lib == lib_name:
                            filtered_items.append(item)
                    elif lib_name:
                        if result_lib.startswith(lib_name):
                            filtered_items.append(item)
                    else:
                        filtered_items.append(item)

                for item in filtered_items:
                    item['_query_target'] = target
                    item['_query_reaction'] = reaction_str
                    item['_query_quantity'] = quantity

                all_results.extend(filtered_items)

        # Deduplicate
        seen = {}
        for item in all_results:
            key = (item.get('target', ''), item.get('reaction', ''),
                   item.get('library', ''), item.get('eval_group', ''))
            if key not in seen or item.get('num_points', 0) > seen[key].get('num_points', 0):
                seen[key] = item

        unique_results = list(seen.values())

        return {
            'results': unique_results,
            'total': len(unique_results),
            'errors': errors,
            'library': library,
        }

    # ── Autocomplete ───────────────────────────────────────────────────

    def get_autocomplete_suggestions(self, field: str, prefix: str) -> List[str]:
        """Get autocomplete suggestions for input fields.

        Args:
            field: 'target', 'reaction', or 'quantity'
            prefix: Input prefix string

        Returns:
            List of suggestion strings.
        """
        # Check cache
        cache_key = f'ac_{field}_{prefix}'
        if self._cache_enabled and cache_key in self._cache:
            return self._cache[cache_key]

        if field == 'target':
            result = self._get_element_suggestions(prefix)
        elif field == 'reaction':
            result = self._get_reaction_suggestions(prefix)
        elif field == 'quantity':
            result = self._get_quantity_suggestions(prefix)
        else:
            result = []

        if self._cache_enabled:
            self._cache[cache_key] = result
        return result

    # ── Parsing Helpers ────────────────────────────────────────────────

    @staticmethod
    def _parse_target(target: str) -> Tuple[str, int]:
        """Parse target string into element symbol and mass number."""
        target = target.strip().replace('-', '').replace('_', '')

        match = re.match(r'^([A-Za-z]+)(\d+)$', target)
        if match:
            return match.group(1).capitalize(), int(match.group(2))

        match = re.match(r'^(\d+)([A-Za-z]+)$', target)
        if match:
            return match.group(2).capitalize(), int(match.group(1))

        if target.isalpha():
            return target.capitalize(), 0

        return target.upper(), 0

    def _parse_search_results(self, data: Dict, include_table: bool = False) -> Dict:
        """Parse Data Explorer API search results."""
        results = []

        if 'aggregations' not in data:
            return {'results': [], 'total': 0, 'page': 1, 'total_pages': 1}

        agg_data = data['aggregations']
        for ds_id, ds in agg_data.items():
            authors = []
            author_val = ds.get('author', '')
            if author_val:
                if isinstance(author_val, str):
                    authors = [author_val]
                elif isinstance(author_val, list):
                    authors = author_val[:3]

            x4_code = ds.get('x4_code', '')
            target = ''
            reaction = ''
            quantity = ds.get('sf6', 'SIG')

            if x4_code:
                match = re.search(r'\((\d+)-([A-Z]+)-(\d+)\(([^\)]+)\)', x4_code)
                if match:
                    elem = match.group(2)
                    mass = match.group(3)
                    target = f"{elem}-{mass}"
                    reaction = match.group(4)

            metadata = self._fetch_metadata_from_api(ds_id)
            year = metadata.get('year', 0) or ds.get('year', 0)

            results.append({
                'id': ds_id,
                'dataset_id': ds_id,
                'target': target or ds.get('sf4', ''),
                'reaction': reaction,
                'quantity': quantity,
                'year': year,
                'authors': authors,
                'title': metadata.get('title', ''),
                'journal': metadata.get('journal', ''),
                'e_min': ds.get('e_inc_min', 0),
                'e_max': ds.get('e_inc_max', 0),
                'num_points': ds.get('points', 0),
                'reference': metadata.get('reference', f"EXFOR Entry: {ds_id}"),
                'doi': metadata.get('doi', ''),
                'datatable': ds.get('datatable', {}),
                'mt': ds.get('mt', 0),
                'mf': ds.get('mf', 0),
                'points': ds.get('points', 0),
            })

        return {'results': results, 'total': len(results), 'page': 1, 'total_pages': 1}

    def _parse_x4list_xml_results(self, xml_text: str, include_table: bool = False) -> Dict:
        """Parse x4list XML format results."""
        import xml.etree.ElementTree as ET
        results = []

        try:
            root = ET.fromstring(xml_text)
            for reaction_elem in root.findall('reaction'):
                reaction_code = reaction_elem.get('code', '')
                for ds_elem in reaction_elem.findall('dataset'):
                    ds_id = ds_elem.get('id', '')
                    author_val = ds_elem.get('a1', '')
                    authors = [author_val] if author_val else []

                    pt_val = ds_elem.get('pt', '0')
                    try:
                        num_points = int(pt_val)
                    except ValueError:
                        num_points = 0

                    en_str = ds_elem.get('en', '')
                    e_min, e_max = 0, 0
                    if en_str:
                        try:
                            en_parts = en_str.split()
                            e_min = float(en_parts[0])
                            e_max = float(en_parts[-1])
                        except (ValueError, IndexError):
                            pass

                    year_val = ds_elem.get('year', '0')
                    try:
                        year = int(year_val)
                    except ValueError:
                        year = 0

                    quantity = 'SIG'
                    if ',DA' in reaction_code or ',DA/' in reaction_code:
                        quantity = 'DA'

                    results.append({
                        'id': ds_id, 'dataset_id': ds_id,
                        'target': '', 'reaction': reaction_code,
                        'quantity': quantity, 'year': year,
                        'authors': authors, 'title': '', 'journal': '',
                        'e_min': e_min, 'e_max': e_max,
                        'num_points': num_points,
                        'reference': ds_elem.get('ref', f"EXFOR Entry: {ds_id}"),
                        'doi': '', 'datatable': {},
                        'mt': 0, 'mf': 0, 'points': 0,
                    })
        except Exception:
            pass

        return {'results': results, 'total': len(results), 'page': 1, 'total_pages': 1}

    def _parse_endf_results(self, data: Dict, library: str) -> Dict:
        """Parse ENDF e4list API results."""
        results = []

        if 'sections' in data:
            for sec in data['sections']:
                ds_id = sec.get('SectID', sec.get('PenSectID', ''))
                pen_sect_id = sec.get('PenSectID', '')
                lib = sec.get('LibName', library)

                authors = []
                auth = sec.get('AUTH', '')
                if auth:
                    authors = [auth]

                eval_group = ''
                if auth:
                    if 'Collaboration' in auth and ('/' in auth or 'Inden' in auth or 'Cielo' in auth):
                        eval_group = auth
                    elif 'INDEN' in lib:
                        if 'Aug2023' in lib:
                            eval_group = 'Lanl/Inden Collaboration'
                        elif 'Oct2022' in lib:
                            eval_group = 'IAEA Cielo Collaboration'
                    elif 'ENDF/B-VIII.1' in lib:
                        eval_group = 'LANL/INDEN'

                date_str = sec.get('DATE', '')
                year = 2020
                if date_str:
                    try:
                        if len(date_str) >= 4 and date_str[:4].isdigit():
                            year = int(date_str[:4])
                        elif len(date_str) >= 2 and date_str[:2].isdigit():
                            year = 2000 + int(date_str[:2])
                    except ValueError:
                        pass

                results.append({
                    'id': ds_id, 'dataset_id': ds_id,
                    'target': sec.get('Targ', ''),
                    'reaction': sec.get('R', sec.get('RC', '')),
                    'quantity': 'SIG', 'year': year,
                    'authors': authors,
                    'eval_id': sec.get('EvalID', 0),
                    'eval_group': eval_group,
                    'title': f'{lib} Evaluated Data',
                    'journal': lib,
                    'e_min': 0, 'e_max': 0, 'num_points': 0,
                    'reference': f'{lib} Library',
                    'doi': '', 'datatable': {},
                    'mt': sec.get('MT', 0), 'mf': sec.get('MF', 0),
                    'mod': sec.get('MOD', 0), 'points': 0,
                    'library': lib,
                    'is_evaluated': True,
                    'sect_id': ds_id, 'pen_sect_id': pen_sect_id,
                    'lib_id': sec.get('LibID', 0),
                })

        return {'results': results, 'total': len(results), 'page': 1, 'total_pages': 1}

    @staticmethod
    def _parse_endf_data(data: Dict) -> Dict:
        """Parse ENDF e4sig data response."""
        energies, cross_sections, d_energies, d_cross_sections = [], [], [], []

        if 'datasets' in data:
            for ds in data['datasets']:
                for point in ds.get('pts', []):
                    e = point.get('E', point.get('e', 0))
                    if e:
                        energies.append(float(e))

                    xs = point.get('Sig', point.get('SIG', point.get('xs', 0)))
                    if xs:
                        cross_sections.append(float(xs))

                    dxs = point.get('dSig', point.get('dXS', point.get('dsig', None)))
                    if dxs is not None:
                        d_cross_sections.append(float(dxs))

        return {
            'energies': energies,
            'cross_sections': cross_sections,
            'd_energies': d_energies,
            'd_cross_sections': d_cross_sections,
        }

    def _merge_results_by_author_year(self, main_results: List[Dict],
                                       fallback_results: List[Dict]) -> List[Dict]:
        """Merge main and fallback API results by author+year."""
        merged = {}
        for r in main_results:
            key = self._get_author_year_key(r)
            if key and key not in merged:
                merged[key] = r

        for r in fallback_results:
            key = self._get_author_year_key(r)
            if key and key not in merged:
                merged[key] = r

        return list(merged.values())

    @staticmethod
    def _get_author_year_key(result: Dict) -> str:
        """Generate unique key from first author + year."""
        authors = result.get('authors', [])
        year = result.get('year', 0)
        if not authors or year == 0:
            return ''
        author = authors[0].replace('+', '').strip()
        return f"{author}_{year}"

    def _search_with_wildcard(self, target: str, reaction: str,
                               quantity: str, library: str) -> Dict:
        """Handle wildcard reaction searches (e.g. n,*)."""
        all_reactions = self._get_reaction_suggestions('')
        wildcard_reactions = [r for r in all_reactions if r.startswith('n,') and r != 'n,*']

        base_reaction = reaction.replace('*', '').strip(',')
        if base_reaction:
            wildcard_reactions = [r for r in wildcard_reactions if r.startswith(base_reaction)]

        lib_name = library.split('-')[0] if '-' in library else library
        lib_version = library.split('-')[1] if '-' in library else ''

        all_results = []
        for rx in wildcard_reactions:
            result = self.search_evaluated(target, rx, quantity, library)
            for item in result.get('results', []):
                result_lib = item.get('library', '')
                if lib_name and lib_version:
                    if result_lib == library or result_lib == lib_name:
                        all_results.append(item)
                elif lib_name:
                    if result_lib.startswith(lib_name):
                        all_results.append(item)
                else:
                    all_results.append(item)

        seen = set()
        unique_results = []
        for item in all_results:
            ds_id = item.get('dataset_id')
            if ds_id not in seen:
                seen.add(ds_id)
                unique_results.append(item)

        return {'results': unique_results, 'total': len(unique_results)}

    # ── Autocomplete Data ──────────────────────────────────────────────

    @staticmethod
    def _get_element_suggestions(prefix: str) -> List[str]:
        elements = [
            'H1', 'H2', 'H3', 'He3', 'He4',
            'Li6', 'Li7', 'Be9', 'B10', 'B11',
            'C12', 'C13', 'N14', 'N15', 'O16', 'O17',
            'F19', 'Ne20', 'Ne21', 'Ne22', 'Na23',
            'Mg24', 'Mg25', 'Mg26', 'Al27', 'Si28',
            'Si29', 'Si30', 'P31', 'S32', 'S33',
            'S34', 'Cl35', 'Cl37', 'K39', 'K40',
            'K41', 'Ca40', 'Ca42', 'Ca43', 'Ca44',
            'Ca46', 'Sc45', 'Ti46', 'Ti47', 'Ti48',
            'Ti49', 'Ti50', 'V50', 'V51', 'Cr50',
            'Cr52', 'Cr53', 'Cr54', 'Mn55', 'Fe54',
            'Fe56', 'Fe57', 'Fe58', 'Co59', 'Ni58',
            'Ni60', 'Ni61', 'Ni62', 'Ni64', 'Cu63',
            'Cu65', 'Zn64', 'Zn66', 'Zn67', 'Zn68',
            'Zn70', 'Ga69', 'Ga71', 'Ge70', 'Ge72',
            'Ge73', 'Ge74', 'Ge76', 'As75', 'Se74',
            'Se76', 'Se77', 'Se78', 'Se80', 'Se82',
            'Br79', 'Br81', 'Kr78', 'Kr80', 'Kr82',
            'Kr83', 'Kr84', 'Kr86', 'Rb85', 'Rb87',
            'Sr86', 'Sr87', 'Sr88', 'Y89', 'Zr90',
            'Zr91', 'Zr92', 'Zr94', 'Zr96', 'Nb93',
            'Mo92', 'Mo94', 'Mo95', 'Mo96', 'Mo97',
            'Mo98', 'Mo100', 'Ru96', 'Ru98', 'Ru99',
            'Ru100', 'Ru101', 'Ru102', 'Ru104', 'Rh103',
            'Pd102', 'Pd104', 'Pd105', 'Pd106', 'Pd108',
            'Pd110', 'Ag107', 'Ag109', 'Cd106', 'Cd108',
            'Cd110', 'Cd111', 'Cd112', 'Cd113', 'Cd114',
            'Cd116', 'In113', 'In115', 'Sn112', 'Sn114',
            'Sn115', 'Sn116', 'Sn117', 'Sn118', 'Sn119',
            'Sn120', 'Sn122', 'Sn124', 'Sb121', 'Sb123',
            'Te120', 'Te122', 'Te123', 'Te124', 'Te125',
            'Te126', 'Te128', 'Te130', 'I127', 'Xe124',
            'Xe126', 'Xe128', 'Xe129', 'Xe130', 'Xe131',
            'Xe132', 'Xe134', 'Xe136', 'Cs133', 'Ba130',
            'Ba132', 'Ba134', 'Ba135', 'Ba136', 'Ba137',
            'Ba138', 'La138', 'La139', 'Ce140', 'Ce142',
            'Pr141', 'Nd142', 'Nd143', 'Nd144', 'Nd145',
            'Nd146', 'Nd148', 'Sm144', 'Sm147', 'Sm148',
            'Sm149', 'Sm150', 'Sm152', 'Sm154', 'Eu151',
            'Eu153', 'Gd152', 'Gd154', 'Gd155', 'Gd156',
            'Gd157', 'Gd158', 'Gd160', 'Tb159', 'Dy156',
            'Dy158', 'Dy160', 'Dy161', 'Dy162', 'Dy163',
            'Dy164', 'Ho165', 'Er162', 'Er164', 'Er166',
            'Er167', 'Er168', 'Er170', 'Tm169', 'Yb168',
            'Yb170', 'Yb172', 'Lu175', 'Lu176', 'Hf174',
            'Hf176', 'Hf177', 'Hf178', 'Hf179', 'Hf180',
            'Ta180', 'Ta181', 'W180', 'W182', 'W183',
            'W184', 'W186', 'Re185', 'Re187', 'Os184',
            'Os186', 'Os187', 'Os188', 'Os189', 'Os190',
            'Os192', 'Ir191', 'Ir193', 'Pt190', 'Pt192',
            'Pt194', 'Pt195', 'Pt196', 'Pt198', 'Au197',
            'Hg196', 'Hg198', 'Hg199', 'Hg200', 'Hg201',
            'Hg202', 'Hg204', 'Tl203', 'Tl205', 'Pb204',
            'Pb206', 'Pb207', 'Pb208', 'Bi209', 'Po209',
            'Rn222', 'Ra226', 'Th230', 'Th232', 'Pa231',
            'Pa233', 'U234', 'U235', 'U236', 'U238',
            'Np237', 'Pu238', 'Pu239', 'Pu240', 'Pu242',
            'Am241', 'Am243', 'Cm244', 'Cm245', 'Cm246',
            'Cf252',
        ]
        prefix_upper = prefix.upper()
        return [e for e in elements if e.upper().startswith(prefix_upper)][:20]

    @staticmethod
    def _get_reaction_suggestions(prefix: str) -> List[str]:
        reactions = [
            'n,tot', 'n,el', 'n,inel', 'n,2n', 'n,3n',
            'n,4n', 'n,5n', 'n,6n', 'n,7n', 'n,8n',
            'n,p', 'n,d', 'n,t', 'n,he3', 'n,a',
            'n,2a', 'n,na', 'n,np', 'n,nd', 'n,nt',
            'n,n2a', 'n,npd', 'n,g', 'n,pn', 'n,dn',
            'n,t2n', 'n,he3n', 'n,an', 'n,2p', 'n,pa',
            'n,e', 'n,ec', 'n,mu-', 'n,mu+', 'n,xi-',
            'n,xi0', 'n,pi-', 'n,pi+', 'n,k-', 'n,k+',
            'n,*',
            'p,tot', 'p,el', 'p,inel', 'p,2n', 'p,3n',
            'p,4n', 'p,p', 'p,d', 'p,t', 'p,he3',
            'p,a', 'p,2a', 'p,pa', 'p,na', 'p,np',
            'p,g', 'p,xn',
            'd,tot', 'd,el', 'd,inel', 'd,2n', 'd,3n',
            'd,p', 'd,d', 'd,t', 'd,he3', 'd,a', 'd,g',
            'a,tot', 'a,el', 'a,inel', 'a,2n', 'a,p',
            'a,d', 'a,t', 'a,he3', 'a,a',
            'g,n', 'g,p', 'g,d', 'g,t', 'g,a',
            'x,n', 'x,p', 'x,tot',
        ]
        if not prefix:
            return reactions[:50]
        prefix_clean = prefix.replace(',', '').strip().lower()
        return [r for r in reactions if r.replace(',', '').startswith(prefix_clean)][:20]

    @staticmethod
    def _get_quantity_suggestions(prefix: str) -> List[str]:
        quantities = [
            'SIG', 'TOT', 'EL', 'INL', 'NON',
            'NX1', 'NX2', 'NX3', 'NX4', 'NX5',
            'XSP', 'XSD', 'XST', 'XS2T', 'XS3T', 'XS4T',
            'XS0', 'XS01', 'XS02', 'XS03', 'XS04',
            'XS05', 'XS10', 'XS11', 'XS12', 'XS13',
            'XS20', 'XS21', 'XS22', 'XS30', 'XS31',
            'XS40', 'XS41', 'XS50', 'XS51',
            'SIG0', 'SIG1', 'SIG2', 'SIG3', 'SIG4',
            'MT1', 'MT2', 'MT3', 'MT4', 'MT5',
            'MT11', 'MT16', 'MT17', 'MT18', 'MT19',
            'MT20', 'MT21', 'MT22', 'MT23', 'MT24',
            'MT25', 'MT26', 'MT27', 'MT28', 'MT29',
            'MT30', 'MT31', 'MT32', 'MT33', 'MT34',
            'MT35', 'MT36', 'MT37', 'MT38', 'MT39',
            'MT40', 'MT41', 'MT42', 'MT43', 'MT44',
            'MT45', 'MT46', 'MT47', 'MT48', 'MT49',
            'MT50', 'MT51', 'MT52', 'MT53', 'MT54',
            'MT55', 'MT56', 'MT57', 'MT58', 'MT59',
            'MT60', 'MT61', 'MT62', 'MT63', 'MT64',
            'MT65', 'MT66', 'MT67', 'MT68', 'MT69',
            'MT70', 'MT71', 'MT72', 'MT73', 'MT74',
            'MT75', 'MT76', 'MT77', 'MT78', 'MT79',
            'MT80', 'MT81', 'MT82', 'MT83', 'MT84',
            'MT85', 'MT86', 'MT87', 'MT88', 'MT89',
            'MT90', 'MT91', 'MT92', 'MT93', 'MT94',
            'MT95', 'MT96', 'MT100', 'MT101', 'MT102',
            'MT103', 'MT104', 'MT105', 'MT106', 'MT107',
            'MT108', 'MT109', 'MT110', 'MT111', 'MT112',
            'RSC', 'RSL', 'RSG', 'DA', 'K0', 'K1',
            'K2', 'K3', 'K4', 'K5', 'POL', 'ASY',
            'COH', 'INC', 'SUM', 'NUE', 'NU', 'NM',
            'FIS', 'PR', 'NR', 'ND', 'NT', 'NHE3',
            'NA', 'NN', 'NP', 'N2P', 'N3P', 'MUBAR',
            'DIFF', 'TRANS', 'AV', 'MLT', 'E', 'DE',
            'T', 'DT', 'WID', 'R0', 'RN', 'RI', 'R',
            'S', 'S1', 'S2', 'S3', 'S4',
        ]
        prefix_upper = prefix.upper()
        return [q for q in quantities if q.startswith(prefix_upper)][:20]
