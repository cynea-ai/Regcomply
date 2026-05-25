"""legislation.gov.uk API source connector for UK statutes and statutory instruments."""
import httpx
from bs4 import BeautifulSoup


BASE_URL = "https://www.legislation.gov.uk"

# Key UK regulation types
REGULATION_TYPES = [
    "ukpga",  # UK Public General Acts
    "uksi",   # UK Statutory Instruments
]

SEARCH_TERMS = [
    "financial services",
    "data protection",
    "money laundering",
    "payment services",
    "artificial intelligence",
    "mining",
    "consumer protection",
]


async def fetch_recent_legislation(
    year: int | None = None,
    per_page: int = 30,
) -> list[dict]:
    """Fetch recent UK legislation from legislation.gov.uk."""
    import datetime
    if not year:
        year = datetime.date.today().year

    results = []

    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        for reg_type in REGULATION_TYPES:
            try:
                url = f"{BASE_URL}/{reg_type}/{year}/data.feed"
                resp = await client.get(url)
                resp.raise_for_status()

                soup = BeautifulSoup(resp.text, "html.parser")
                entries = soup.find_all("entry")

                for entry in entries[:per_page]:
                    title = entry.find("title")
                    link = entry.find("link", rel="self")
                    updated = entry.find("updated")

                    if not title:
                        continue

                    title_text = title.get_text(strip=True)

                    results.append({
                        "source": "legislation_uk",
                        "jurisdiction": "UK",
                        "title": title_text,
                        "reference_number": _extract_ref(link.get("href", "") if link else ""),
                        "url": link.get("href", "").replace("/data.xml", "") if link else "",
                        "effective_date": updated.get_text(strip=True)[:10] if updated else None,
                        "summary": "",
                        "source_agency": "UK Parliament",
                        "document_type": reg_type,
                        "sectors": _infer_sectors_uk(title_text),
                    })

            except Exception as e:
                print(f"legislation.gov.uk error ({reg_type}): {e}")

    return results


async def fetch_legislation_text(url: str) -> str:
    """Fetch the full text of a UK legislation document."""
    if not url:
        return ""

    data_url = url.rstrip("/") + "/data.xml"
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        try:
            resp = await client.get(data_url)
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")
            # Extract body text from legislation XML
            body = soup.find("body") or soup
            for tag in body(["style", "script"]):
                tag.decompose()
            return body.get_text(separator="\n", strip=True)
        except Exception as e:
            print(f"Error fetching UK legislation text: {e}")
            return ""


def _extract_ref(url: str) -> str:
    """Extract reference number from legislation.gov.uk URL."""
    parts = url.replace(BASE_URL + "/", "").split("/")
    if len(parts) >= 2:
        return f"{parts[0].upper()} {'/'.join(parts[1:3])}"
    return ""


def _infer_sectors_uk(title: str) -> list[str]:
    """Infer sectors from UK legislation title."""
    title_lower = title.lower()
    sectors = []

    if any(k in title_lower for k in ["financial", "banking", "credit", "insurance"]):
        sectors.append("financial_services")
    if any(k in title_lower for k in ["payment", "fintech", "digital"]):
        sectors.append("fintech")
    if any(k in title_lower for k in ["data", "privacy", "information"]):
        sectors.append("data_protection")
    if any(k in title_lower for k in ["technology", "artificial", "cyber"]):
        sectors.append("technology")
    if any(k in title_lower for k in ["mining", "mineral", "environment"]):
        sectors.append("mining")
    if any(k in title_lower for k in ["money laundering", "proceeds of crime", "sanctions"]):
        sectors.append("financial_services")

    return sectors or ["financial_services"]
