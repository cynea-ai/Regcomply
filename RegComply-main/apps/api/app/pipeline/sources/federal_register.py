"""Federal Register API source connector for US federal regulations."""
import httpx
from datetime import date


BASE_URL = "https://www.federalregister.gov/api/v1"

# Key agencies for financial/tech regulation
AGENCIES = [
    "securities-and-exchange-commission",
    "consumer-financial-protection-bureau",
    "commodity-futures-trading-commission",
    "financial-crimes-enforcement-network",
    "federal-reserve-system",
    "federal-deposit-insurance-corporation",
    "office-of-the-comptroller-of-the-currency",
    "federal-trade-commission",
]


async def fetch_recent_rules(
    days_back: int = 90,
    per_page: int = 50,
) -> list[dict]:
    """Fetch recent final rules and proposed rules from the Federal Register API."""
    results = []
    from_date = date.today().replace(day=1)
    if days_back > 30:
        from_date = date.today().replace(month=max(1, date.today().month - (days_back // 30)))

    params = {
        "conditions[type][]": ["RULE", "PRORULE"],
        "conditions[agencies][]": AGENCIES,
        "conditions[publication_date][gte]": from_date.isoformat(),
        "per_page": per_page,
        "order": "newest",
        "fields[]": [
            "title", "abstract", "document_number", "html_url",
            "publication_date", "agencies", "full_text_xml_url",
            "type", "regulation_id_numbers",
        ],
    }

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(f"{BASE_URL}/documents.json", params=params)
            resp.raise_for_status()
            data = resp.json()

            for doc in data.get("results", []):
                results.append({
                    "source": "federal_register",
                    "jurisdiction": "US",
                    "title": doc.get("title", ""),
                    "reference_number": doc.get("document_number", ""),
                    "url": doc.get("html_url", ""),
                    "effective_date": doc.get("publication_date"),
                    "summary": doc.get("abstract", ""),
                    "source_agency": ", ".join(
                        a.get("name", "") for a in doc.get("agencies", [])
                    ),
                    "document_type": doc.get("type", ""),
                    "full_text_url": doc.get("full_text_xml_url"),
                    "sectors": _infer_sectors(doc),
                })
        except Exception as e:
            print(f"Federal Register API error: {e}")

    return results


async def fetch_document_text(full_text_url: str) -> str:
    """Fetch the full text of a Federal Register document."""
    if not full_text_url:
        return ""

    async with httpx.AsyncClient(timeout=60) as client:
        try:
            resp = await client.get(full_text_url)
            resp.raise_for_status()

            # Parse XML to extract text
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(resp.text, "html.parser")
            # Remove style/script elements
            for tag in soup(["style", "script"]):
                tag.decompose()
            return soup.get_text(separator="\n", strip=True)
        except Exception as e:
            print(f"Error fetching document text: {e}")
            return ""


def _infer_sectors(doc: dict) -> list[str]:
    """Infer applicable sectors from agency names and title."""
    text = (doc.get("title", "") + " " + doc.get("abstract", "")).lower()
    agencies = [a.get("name", "").lower() for a in doc.get("agencies", [])]
    agency_text = " ".join(agencies)

    sectors = []
    if any(k in agency_text for k in ["securities", "financial", "banking", "reserve", "currency", "deposit"]):
        sectors.append("financial_services")
    if any(k in text for k in ["fintech", "payment", "digital asset", "crypto"]):
        sectors.append("fintech")
    if any(k in text for k in ["data protection", "privacy", "personal information"]):
        sectors.append("data_protection")
    if any(k in text for k in ["artificial intelligence", "machine learning", "algorithmic"]):
        sectors.append("technology")
    if any(k in text for k in ["mining", "mineral", "extraction"]):
        sectors.append("mining")
    if any(k in text for k in ["money laundering", "sanctions", "terrorist financing"]):
        sectors.append("financial_services")

    return sectors or ["financial_services"]
