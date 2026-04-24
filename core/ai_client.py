"""Generic AI API client for literature search.

Supports OpenAI-compatible APIs (DeepSeek, OpenAI, etc.)
with configurable URL, API key, and model name.

Uses a two-step approach:
1. Crossref search API (free, reliable, returns verified DOIs)
2. AI API fallback (for items not found in Crossref)
"""

import json
import re
import requests
from typing import Dict, List, Optional

from core.settings import AppSettings


class AIClient:
    """Client for AI APIs to search academic literature."""

    _instance = None

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            "Content-Type": "application/json"
        })
        self._cache = {}
        self._crossref_session = requests.Session()
        self._crossref_session.headers.update({
            "User-Agent": "NEXUS/1.0 (mailto:nexus@nuclear.org)"
        })

    def _resolve_api_url(self, url: str) -> str:
        """Resolve base URL to full chat completions endpoint."""
        url = url.strip().rstrip('/')
        if url.endswith('/chat/completions'):
            return url
        return f"{url}/chat/completions"

    def _get_config(self):
        settings = AppSettings.instance()
        return {
            'url': self._resolve_api_url(settings.ai_api_url),
            'key': settings.ai_api_key,
            'model': settings.ai_model,
        }

    # ── Crossref Search (Primary) ────────────────────────────────────

    def _search_crossref(self, title: str, author: str = "",
                         year: int = 0) -> Optional[Dict]:
        """Search Crossref API for a publication.

        Returns dict with verified DOI and citation info, or None.
        """
        if not title:
            return None

        # Clean title for search
        clean_title = title.lstrip('-').strip()

        params = {
            "query.title": clean_title,
            "rows": 3,
            "select": "DOI,title,author,published-print,published-online,"
                       "container-title,volume,page,type",
        }

        if author:
            params["query.author"] = author
        if year:
            params["filter"] = f"from-pub-date:{year},until-pub-date:{year + 1}"

        try:
            r = self._crossref_session.get(
                "https://api.crossref.org/works",
                params=params, timeout=10
            )

            if r.status_code != 200:
                return None

            items = r.json()["message"]["items"]
            if not items:
                return None

            # Pick the best match (first result)
            item = items[0]
            doi = item.get("DOI", "")

            # Extract year
            pub_date = item.get("published-print") or item.get("published-online") or {}
            date_parts = pub_date.get("date-parts", [[0]])
            found_year = date_parts[0][0] if date_parts[0] else 0

            # Extract authors
            authors = []
            for a in item.get("author", [])[:5]:
                given = a.get("given", "")
                family = a.get("family", "")
                authors.append(f"{given} {family}".strip())

            # Extract journal
            container = item.get("container-title", [])
            journal = container[0] if container else ""

            result = {
                "doi": doi,
                "title": item.get("title", [""])[0],
                "authors": authors,
                "journal": journal,
                "volume": item.get("volume", ""),
                "pages": item.get("page", ""),
                "year": found_year or year,
                "type": item.get("type", "journal-article"),
                "confidence": "high",
                "source": "crossref",
                "success": True,
            }

            # Verify year matches (within 1 year tolerance)
            if year and found_year and abs(found_year - year) > 1:
                result["confidence"] = "medium"
                result["notes"] = f"Year mismatch: expected {year}, found {found_year}"

            return result

        except Exception:
            return None

    # ── AI Search (Fallback) ─────────────────────────────────────────

    def _build_prompt(self, authors: List[str], year: int, title: str = "",
                      journal: str = "", reaction: str = "", target: str = "") -> str:
        query_parts = []
        if authors:
            query_parts.append(f"authors: {', '.join(authors[:3])}")
        if year:
            query_parts.append(f"year: {year}")
        if title:
            query_parts.append(f"title: {title}")
        if journal:
            query_parts.append(f"journal code: {journal}")
        if reaction and target:
            query_parts.append(f"nuclear reaction: {target}({reaction})")

        query = "; ".join(query_parts)

        return f"""I need to find the complete citation information for a nuclear physics publication.
This was NOT found in the Crossref database, so it may be a conference proceeding, 
technical report, thesis, or informal publication.

Available clues:
{query}

IMPORTANT INSTRUCTIONS:
1. If this is a CONFERENCE PROCEEDING, provide conference name, location, proceedings info. Do NOT invent a DOI.
2. If this is a TECHNICAL REPORT, provide the report number and institution. Do NOT invent a DOI.
3. If this is only a MEETING ABSTRACT, state that clearly. Do NOT invent a DOI.
4. If you are NOT CERTAIN about a DOI, leave it empty. Do NOT guess or fabricate DOIs.

Respond ONLY with valid JSON:
{{
    "type": "journal/conference/report/abstract/thesis",
    "doi": "",
    "title": "Full paper title",
    "authors": ["Author1", "Author2"],
    "journal": "Full journal name",
    "volume": "",
    "pages": "",
    "year": 20XX,
    "publisher": "",
    "conference": "",
    "report_number": "",
    "institution": "",
    "confidence": "high/medium/low",
    "notes": "Any additional context"
}}"""

    def _search_ai(self, authors: List[str], year: int, title: str = "",
                   journal: str = "", reaction: str = "", target: str = "") -> Dict:
        """Search for literature using AI API (fallback)."""
        config = self._get_config()
        if not config['key'] or not config['url']:
            return {"error": "AI API not configured", "success": False}

        prompt = self._build_prompt(authors, year, title, journal, reaction, target)

        try:
            self._session.headers.update({
                "Authorization": f"Bearer {config['key']}"
            })

            response = self._session.post(
                config['url'],
                json={
                    "model": config['model'],
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are an academic literature search assistant "
                                "specializing in nuclear physics. Your task is to find "
                                "complete citation information for nuclear reaction "
                                "experiments. CRITICAL: Never fabricate or guess a DOI. "
                                "Only provide a DOI if you are absolutely certain it is correct. "
                                "Always respond with valid JSON only."
                            )
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000
                },
                timeout=60
            )

            if response.status_code != 200:
                return {
                    "error": f"API error: {response.status_code}",
                    "success": False
                }

            data = response.json()
            content = data["choices"][0]["message"]["content"]

            result = self._parse_ai_response(content)

            # Verify AI-returned DOI via Crossref
            if result.get('doi'):
                if not self._verify_doi(result['doi']):
                    result['doi_unverified'] = result['doi']
                    result['doi'] = ''
                    result['notes'] = (result.get('notes', '') +
                                       ' [AI-provided DOI could not be verified]')

            result['source'] = 'ai'
            return result

        except requests.exceptions.Timeout:
            return {"error": "Request timeout", "success": False}
        except Exception as e:
            return {"error": str(e), "success": False}

    # ── Combined Search ──────────────────────────────────────────────

    def search_literature(
        self,
        authors: List[str],
        year: int,
        title: str = "",
        journal: str = "",
        reaction: str = "",
        target: str = ""
    ) -> Dict:
        """Search for literature: Crossref first, AI fallback.

        Returns:
            Dict with citation info and 'source' key ('crossref' or 'ai').
        """
        # Check cache
        cache_key = f"{','.join(authors[:2])}_{year}_{target}_{reaction}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Step 1: Try Crossref
        first_author = authors[0].split(',')[0].strip() if authors else ""
        cr_result = self._search_crossref(title, first_author, year)

        if cr_result and cr_result.get('doi'):
            self._cache[cache_key] = cr_result
            return cr_result

        # Step 2: Try AI
        ai_result = self._search_ai(
            authors, year, title, journal, reaction, target
        )

        # If Crossref found something without DOI, merge with AI info
        if cr_result and ai_result.get('success'):
            merged = dict(cr_result)
            # AI may provide type/conference/institution that Crossref doesn't
            if ai_result.get('type') and ai_result['type'] != 'journal-article':
                merged['type'] = ai_result['type']
            for key in ['conference', 'report_number', 'institution',
                        'publisher', 'notes', 'confidence']:
                if ai_result.get(key):
                    merged[key] = ai_result[key]
            if ai_result.get('doi'):
                merged['doi'] = ai_result['doi']
            elif ai_result.get('doi_unverified'):
                merged['doi_unverified'] = ai_result['doi_unverified']
            merged['source'] = 'crossref+ai'
            self._cache[cache_key] = merged
            return merged

        if ai_result.get('success'):
            self._cache[cache_key] = ai_result
            return ai_result

        # Return Crossref partial result if AI also failed
        if cr_result:
            self._cache[cache_key] = cr_result
            return cr_result

        return {"success": False, "source": "none"}

    # ── Parsing & Verification ───────────────────────────────────────

    def _parse_ai_response(self, content: str) -> Dict:
        """Parse AI response and extract structured data."""
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            try:
                result = json.loads(json_match.group())
                # Map AI type to standard type
                lit_type = result.get("type", "journal")
                return {
                    "type": lit_type,
                    "doi": result.get("doi", ""),
                    "title": result.get("title", ""),
                    "authors": result.get("authors", []),
                    "journal": result.get("journal", ""),
                    "volume": result.get("volume", ""),
                    "pages": result.get("pages", ""),
                    "year": result.get("year", 0),
                    "publisher": result.get("publisher", ""),
                    "conference": result.get("conference", ""),
                    "report_number": result.get("report_number", ""),
                    "institution": result.get("institution", ""),
                    "confidence": result.get("confidence", "low"),
                    "notes": result.get("notes", ""),
                    "success": True
                }
            except json.JSONDecodeError:
                pass

        doi_match = re.search(r'10\.\d{4,}/[^\s",]+', content)
        if doi_match:
            return {
                "doi": doi_match.group(0),
                "raw_response": content,
                "success": True,
                "confidence": "low"
            }

        return {
            "doi": "",
            "raw_response": content,
            "success": False,
            "confidence": "low"
        }

    def _verify_doi(self, doi: str) -> bool:
        """Verify a DOI exists via Crossref API."""
        try:
            r = requests.get(
                f"https://api.crossref.org/works/{doi}",
                timeout=10,
                headers={"User-Agent": "NEXUS/1.0 (mailto:nexus@nuclear.org)"}
            )
            return r.status_code == 200
        except Exception:
            return True  # Give benefit of the doubt if Crossref is unreachable

    def test_connection(self, api_url: str, api_key: str, model: str) -> Dict:
        """Test AI API connection with given credentials."""
        resolved_url = self._resolve_api_url(api_url)
        try:
            response = requests.post(
                resolved_url,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": "Hello"}],
                    "max_tokens": 5
                },
                timeout=15
            )

            if response.status_code == 200:
                return {"success": True, "message": "连接成功"}
            elif response.status_code == 401:
                return {"success": False, "message": "API Key 无效"}
            elif response.status_code == 404:
                return {"success": False, "message": "API URL 或模型名称无效"}
            else:
                return {
                    "success": False,
                    "message": f"连接失败 (HTTP {response.status_code})"
                }

        except requests.exceptions.Timeout:
            return {"success": False, "message": "连接超时"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "message": "无法连接到服务器"}
        except Exception as e:
            return {"success": False, "message": f"错误: {str(e)}"}
