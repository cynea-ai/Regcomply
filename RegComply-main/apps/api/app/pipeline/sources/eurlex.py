"""EUR-Lex SPARQL endpoint connector for EU directives and regulations."""
import httpx
from datetime import date


SPARQL_ENDPOINT = "https://publications.europa.eu/webapi/rdf/sparql"

SPARQL_QUERY = """
PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

SELECT DISTINCT
  ?cellarURIs
  ?title
  ?celex
  ?date_document
  ?date_entry_into_force
  ?form
WHERE {{
  ?cellarURIs cdm:work_has_resource-type ?type .
  FILTER(?type IN (
    <http://publications.europa.eu/resource/authority/resource-type/REG>,
    <http://publications.europa.eu/resource/authority/resource-type/DIR>,
    <http://publications.europa.eu/resource/authority/resource-type/REG_IMPL>,
    <http://publications.europa.eu/resource/authority/resource-type/REG_DEL>
  ))

  ?cellarURIs cdm:resource_legal_date_entry-into-force ?date_entry_into_force .
  FILTER(?date_entry_into_force >= "{from_date}"^^xsd:date)

  OPTIONAL {{ ?cellarURIs cdm:work_date_document ?date_document . }}
  OPTIONAL {{
    ?cellarURIs cdm:work_has_expression ?expr .
    ?expr cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> .
    ?expr cdm:expression_title ?title .
  }}
  OPTIONAL {{ ?cellarURIs cdm:resource_legal_id_celex ?celex . }}
  OPTIONAL {{ ?cellarURIs cdm:work_has_resource-type ?form . }}
}}
ORDER BY DESC(?date_entry_into_force)
LIMIT {limit}
"""


async def fetch_recent_eu_legislation(
    days_back: int = 365,
    limit: int = 50,
) -> list[dict]:
    """Fetch recent EU legislation from EUR-Lex via SPARQL."""
    from_date = date.today().replace(year=date.today().year - (days_back // 365 or 1))
    query = SPARQL_QUERY.format(from_date=from_date.isoformat(), limit=limit)

    results = []

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(
                SPARQL_ENDPOINT,
                params={"query": query, "format": "application/json"},
                headers={"Accept": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()

            for binding in data.get("results", {}).get("bindings", []):
                title = binding.get("title", {}).get("value", "")
                if not title:
                    continue

                celex = binding.get("celex", {}).get("value", "")
                entry_date = binding.get("date_entry_into_force", {}).get("value", "")
                cellar_uri = binding.get("cellarURIs", {}).get("value", "")

                # Build EUR-Lex URL from CELEX number
                eurlex_url = f"https://eur-lex.europa.eu/eli/celex/{celex}" if celex else ""

                results.append({
                    "source": "eurlex",
                    "jurisdiction": "EU",
                    "title": _clean_title(title),
                    "reference_number": celex,
                    "url": eurlex_url,
                    "effective_date": entry_date[:10] if entry_date else None,
                    "summary": "",
                    "source_agency": "European Parliament",
                    "document_type": _get_doc_type(binding),
                    "cellar_uri": cellar_uri,
                    "sectors": _infer_sectors_eu(title),
                })

        except Exception as e:
            print(f"EUR-Lex SPARQL error: {e}")

    return results


async def fetch_eu_legislation_text(cellar_uri: str) -> str:
    """Fetch the full text of an EU legislation document from Cellar."""
    if not cellar_uri:
        return ""

    # Try to get HTML version
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        try:
            resp = await client.get(
                cellar_uri,
                headers={"Accept": "text/html, application/xhtml+xml"},
            )
            resp.raise_for_status()

            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["style", "script", "nav", "header", "footer"]):
                tag.decompose()
            return soup.get_text(separator="\n", strip=True)
        except Exception as e:
            print(f"Error fetching EU legislation text: {e}")
            return ""


def _clean_title(title: str) -> str:
    """Clean up EUR-Lex title formatting."""
    # Remove language markers
    title = title.strip()
    if title.startswith("Regulation") or title.startswith("Directive"):
        return title
    return title


def _get_doc_type(binding: dict) -> str:
    """Extract document type from SPARQL result."""
    form = binding.get("form", {}).get("value", "")
    if "REG" in form:
        return "regulation"
    if "DIR" in form:
        return "directive"
    return "regulation"


def _infer_sectors_eu(title: str) -> list[str]:
    """Infer sectors from EU legislation title."""
    title_lower = title.lower()
    sectors = []

    if any(k in title_lower for k in ["financial", "banking", "credit", "markets", "capital"]):
        sectors.append("financial_services")
    if any(k in title_lower for k in ["payment", "crypto", "digital"]):
        sectors.append("fintech")
    if any(k in title_lower for k in ["data protection", "privacy", "personal data"]):
        sectors.append("data_protection")
    if any(k in title_lower for k in ["artificial intelligence", "machine learning"]):
        sectors.append("technology")
    if any(k in title_lower for k in ["mining", "mineral", "extractive", "environmental", "sustainability"]):
        sectors.append("mining")

    return sectors or ["financial_services"]
