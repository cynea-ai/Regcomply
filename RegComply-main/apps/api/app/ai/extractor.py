import json
from app.config import get_settings

settings = get_settings()

EXTRACTION_PROMPT = """You are an expert regulatory compliance analyst. Extract all discrete regulatory obligations from the following regulation text.

For each obligation, provide:
1. title: Short descriptive title (e.g., "KYC verification requirement")
2. description: Full description of the obligation
3. obligation_type: One of: reporting, disclosure, record_keeping, risk_management, governance, conduct, other
4. severity: One of: critical, high, medium, low
5. frequency: One of: one_time, daily, monthly, quarterly, annual, ongoing, or null
6. deadline_rule: Human-readable deadline (e.g., "30 days after fiscal year end"), or null
7. applicable_sectors: Array of applicable sectors from: financial_services, fintech, payments, mining, environmental, data_protection, technology, insurance, crypto
8. applicable_entity_types: Array from: bank, fintech, corporation, fund, mining_company, insurer
9. source_section: The specific article/section (e.g., "Article 15, Section 3(b)")
10. confidence: Float 0.0-1.0 indicating extraction confidence

Return a JSON array of obligation objects. Be thorough — extract every distinct obligation you can identify.

REGULATION TEXT:
{text}"""


async def extract_obligations(regulation_text: str, regulation_title: str) -> list[dict]:
    """Extract obligations from regulation text using Claude."""
    if not settings.ANTHROPIC_API_KEY:
        return []

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        # Chunk text if too long (Claude has context limits)
        chunks = _chunk_text(regulation_text, max_chars=80000)
        all_obligations = []

        for chunk in chunks:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                messages=[{
                    "role": "user",
                    "content": EXTRACTION_PROMPT.format(text=chunk),
                }],
            )

            content = response.content[0].text
            # Parse JSON from response
            try:
                # Try to find JSON array in response
                start = content.find("[")
                end = content.rfind("]") + 1
                if start >= 0 and end > start:
                    obligations = json.loads(content[start:end])
                    all_obligations.extend(obligations)
            except json.JSONDecodeError:
                continue

        return all_obligations

    except Exception as e:
        print(f"Extraction error: {e}")
        return []


def _chunk_text(text: str, max_chars: int = 80000) -> list[str]:
    """Split text into chunks at paragraph boundaries."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    paragraphs = text.split("\n\n")
    current = ""

    for para in paragraphs:
        if len(current) + len(para) > max_chars:
            if current:
                chunks.append(current)
            current = para
        else:
            current = current + "\n\n" + para if current else para

    if current:
        chunks.append(current)

    return chunks
