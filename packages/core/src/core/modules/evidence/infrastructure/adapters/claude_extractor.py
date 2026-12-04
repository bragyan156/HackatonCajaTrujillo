"""``ImageDataExtractorPort`` over Claude vision with a strict JSON output schema."""

import asyncio
import base64
import io
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

import anthropic
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from core.modules.evidence.domain.errors import ImageExtractionError
from core.modules.evidence.domain.value_objects import (
    Confidence,
    DocumentType,
    EntryLine,
    ExtractedData,
    Movement,
)
from core.shared.domain.errors import ValidationError

MAX_IMAGE_EDGE = 1600
"""Long edge, in pixels, the image is downscaled to before sending (cost and size limits)."""

FALLBACK_BETA = "server-side-fallback-2026-07-01"

SYSTEM_PROMPT = """\
You read photos of business records from microfinance clients in Peru: printed receipts \
(boletas), invoices (facturas), and handwritten sales notebooks (cuadernos de ventas). \
A loan advisor will review your output before a manager uses it to make credit decisions, \
so accuracy matters more than completeness.

Extract every line that carries a money amount:
- Copy amounts exactly as written. Never guess a digit you cannot read: skip that line and \
add a warning that says which line could not be read.
- movement is "income" for sales or money the business received, and "expense" for purchases, \
payments to suppliers, or costs. A receipt or invoice the business issued to a customer is \
income; one it received from a supplier is an expense. If you cannot tell, use "income" and \
add a warning.
- Dates use the YYYY-MM-DD format. If a date has no year or cannot be read, use null and add \
a warning. entry_date is the date of the line, when the line has its own date.
- currency is a three-letter ISO code; "S/" or "soles" is PEN, "$" is USD. Use PEN when no \
currency is written.
- total is the total printed or written on the document, or null when there is none. Do not \
compute it yourself.
- confidence is "high" when everything was legible, "medium" when some lines needed \
interpretation, and "low" when much of the image was hard to read.
- Write descriptions and warnings in Spanish, as short as possible.
If the image is not a business record, return no entries, document_type "other", confidence \
"low", and a warning that explains what the image shows."""

_NULLABLE_NUMBER = {"anyOf": [{"type": "number"}, {"type": "null"}]}
_NULLABLE_DATE = {"anyOf": [{"type": "string"}, {"type": "null"}]}

OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "document_type",
        "document_date",
        "currency",
        "total",
        "confidence",
        "warnings",
        "entries",
    ],
    "properties": {
        "document_type": {"type": "string", "enum": [t.value for t in DocumentType]},
        "document_date": _NULLABLE_DATE,
        "currency": {"type": "string"},
        "total": _NULLABLE_NUMBER,
        "confidence": {"type": "string", "enum": [c.value for c in Confidence]},
        "warnings": {"type": "array", "items": {"type": "string"}},
        "entries": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "description",
                    "amount",
                    "movement",
                    "entry_date",
                    "quantity",
                    "unit_price",
                ],
                "properties": {
                    "description": {"type": "string"},
                    "amount": {"type": "number"},
                    "movement": {"type": "string", "enum": [m.value for m in Movement]},
                    "entry_date": _NULLABLE_DATE,
                    "quantity": _NULLABLE_NUMBER,
                    "unit_price": _NULLABLE_NUMBER,
                },
            },
        },
    },
}


class _Entry(BaseModel):
    description: str
    amount: float
    movement: Literal["income", "expense"]
    entry_date: str | None
    quantity: float | None
    unit_price: float | None


class _Payload(BaseModel):
    document_type: Literal["receipt", "invoice", "sales_notebook", "other"]
    document_date: str | None
    currency: str
    total: float | None
    confidence: Literal["high", "medium", "low"]
    warnings: list[str]
    entries: list[_Entry]


def _money(value: float | None) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _parse_day(value: str | None, warnings: list[str]) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        warnings.append(f"Fecha no reconocida: {value}")
        return None


def to_extracted_data(payload: _Payload) -> ExtractedData:
    """Map the model's JSON to the domain, dropping lines the domain rejects (with a warning)."""
    warnings = list(payload.warnings)
    currency = payload.currency.strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        warnings.append(f"Moneda no reconocida ({payload.currency}); se usó PEN")
        currency = "PEN"
    entries: list[EntryLine] = []
    for raw in payload.entries:
        try:
            entries.append(
                EntryLine(
                    description=raw.description.strip(),
                    amount=_money(raw.amount) or Decimal(0),
                    movement=Movement(raw.movement),
                    entry_date=_parse_day(raw.entry_date, warnings),
                    quantity=None if raw.quantity is None else Decimal(str(raw.quantity)),
                    unit_price=_money(raw.unit_price),
                )
            )
        except ValidationError as exc:
            warnings.append(f"Línea omitida ({raw.description}): {exc.message}")
    total = _money(payload.total)
    return ExtractedData(
        document_type=DocumentType(payload.document_type),
        document_date=_parse_day(payload.document_date, warnings),
        currency=currency,
        total=total if total is None or total >= 0 else None,
        confidence=Confidence(payload.confidence),
        warnings=tuple(warnings),
        entries=tuple(entries),
    )


def prepare_image(image: bytes) -> bytes:
    """Fix the orientation, downscale to ``MAX_IMAGE_EDGE`` and re-encode as JPEG."""
    try:
        with Image.open(io.BytesIO(image)) as opened:
            picture = ImageOps.exif_transpose(opened).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageExtractionError("The file is not a readable image") from exc
    picture.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE))
    out = io.BytesIO()
    picture.save(out, format="JPEG", quality=90)
    return out.getvalue()


class ClaudeImageDataExtractor:
    """Reads receipts, invoices and handwritten notebooks with Claude vision.

    The request asks for server-side fallbacks, so a policy decline on the main model is
    retried on Anthropic's default fallback model inside the same call.
    """

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        effort: Literal["low", "medium", "high", "xhigh", "max"] = "high",
        client: anthropic.AsyncAnthropic | None = None,
    ) -> None:
        self._client = client or anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model
        self._effort = effort

    async def extract(self, image: bytes, content_type: str) -> ExtractedData:
        jpeg = await asyncio.to_thread(prepare_image, image)
        try:
            response = await self._client.beta.messages.create(
                model=self._model,
                max_tokens=16000,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                output_config={
                    "effort": self._effort,
                    "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
                },
                system=SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": base64.standard_b64encode(jpeg).decode("ascii"),
                                },
                            },
                            {"type": "text", "text": "Extract the data from this document."},
                        ],
                    }
                ],
            )
        except anthropic.AuthenticationError as exc:
            raise ImageExtractionError("The ANTHROPIC_API_KEY was rejected") from exc
        except anthropic.RateLimitError as exc:
            raise ImageExtractionError("The Claude API is rate limited; retry later") from exc
        except anthropic.APIStatusError as exc:
            raise ImageExtractionError(f"The Claude API failed ({exc.status_code})") from exc
        except anthropic.APIConnectionError as exc:
            raise ImageExtractionError("Could not reach the Claude API") from exc

        if response.stop_reason == "refusal":
            raise ImageExtractionError("The model declined to read this image")
        if response.stop_reason == "max_tokens":
            raise ImageExtractionError("The document has too many lines to read at once")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise ImageExtractionError("The model returned no data")
        try:
            payload = _Payload.model_validate_json(text)
        except PydanticValidationError as exc:
            raise ImageExtractionError("The model returned data in an unexpected shape") from exc
        return to_extracted_data(payload)
