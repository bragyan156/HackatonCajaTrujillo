import base64
import io
import json
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from PIL import Image
from pydantic import SecretStr

from core.config import Settings
from core.container import build_image_extractor
from core.modules.evidence import (
    ClaudeImageDataExtractor,
    Confidence,
    DocumentType,
    ImageExtractionError,
    Movement,
    UnconfiguredImageDataExtractor,
)
from core.modules.evidence.infrastructure.adapters.claude_extractor import (
    FALLBACK_BETA,
    MAX_IMAGE_EDGE,
    OUTPUT_SCHEMA,
    prepare_image,
)
from core.modules.evidence.infrastructure.mappers import (
    extraction_from_json,
    extraction_to_json,
)
from core.testing import SAMPLE_EXTRACTION

PAYLOAD = {
    "document_type": "sales_notebook",
    "document_date": "2026-01-05",
    "currency": "s/",
    "total": 150.5,
    "confidence": "medium",
    "warnings": ["Una línea ilegible"],
    "entries": [
        {
            "description": " Venta de pan ",
            "amount": 120.505,
            "movement": "income",
            "entry_date": "05/01",
            "quantity": 3,
            "unit_price": 40.1,
        },
        {
            "description": "Compra de harina",
            "amount": -45,
            "movement": "expense",
            "entry_date": None,
            "quantity": None,
            "unit_price": None,
        },
    ],
}


def png(width: int, height: int) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(out, format="PNG")
    return out.getvalue()


class FakeMessages:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


def reply(text: str | None, stop_reason: str = "end_turn") -> Any:
    content = [SimpleNamespace(type="text", text=text)] if text is not None else []
    return SimpleNamespace(stop_reason=stop_reason, content=content)


def extractor(messages: FakeMessages) -> ClaudeImageDataExtractor:
    client: Any = SimpleNamespace(beta=SimpleNamespace(messages=messages))
    return ClaudeImageDataExtractor(api_key="k", model="claude-opus-5-5", client=client)


def test_prepare_image_downscales_to_jpeg_and_rejects_non_images() -> None:
    prepared = prepare_image(png(3200, 800))
    with Image.open(io.BytesIO(prepared)) as image:
        assert image.format == "JPEG" and image.size == (MAX_IMAGE_EDGE, 400)
    with pytest.raises(ImageExtractionError, match="not a readable image"):
        prepare_image(b"%PDF-1.7 not an image")


async def test_extract_sends_the_image_with_schema_and_fallbacks() -> None:
    messages = FakeMessages(reply(json.dumps(PAYLOAD)))
    data = await extractor(messages).extract(png(800, 600), "image/png")

    (call,) = messages.calls
    assert call["model"] == "claude-opus-5-5"
    assert call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    assert call["output_config"]["format"] == {"type": "json_schema", "schema": OUTPUT_SCHEMA}
    image_block = call["messages"][0]["content"][0]
    assert image_block["source"]["media_type"] == "image/jpeg"
    assert base64.standard_b64decode(image_block["source"]["data"])[:2] == b"\xff\xd8"

    assert data.document_type is DocumentType.SALES_NOTEBOOK
    assert data.confidence is Confidence.MEDIUM
    assert data.currency == "PEN" and data.document_date == date(2026, 1, 5)
    assert data.total == Decimal("150.50")
    (line,) = data.entries
    assert line.description == "Venta de pan" and line.amount == Decimal("120.51")
    assert line.movement is Movement.INCOME and line.entry_date is None
    assert line.quantity == Decimal("3") and line.unit_price == Decimal("40.10")
    assert data.warnings[0] == "Una línea ilegible"
    assert any("Moneda no reconocida" in w for w in data.warnings)
    assert any("Fecha no reconocida: 05/01" in w for w in data.warnings)
    assert any("Compra de harina" in w for w in data.warnings)


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (reply(None, "refusal"), "declined"),
        (reply("{", "max_tokens"), "too many lines"),
        (reply(None), "no data"),
        (reply('{"document_type": "boleta"}'), "unexpected shape"),
    ],
)
async def test_unusable_replies_become_extraction_errors(response: Any, message: str) -> None:
    with pytest.raises(ImageExtractionError, match=message):
        await extractor(FakeMessages(response)).extract(png(10, 10), "image/png")


async def test_api_errors_become_extraction_errors() -> None:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    error = anthropic.APIConnectionError(request=request)
    with pytest.raises(ImageExtractionError, match="Could not reach"):
        await extractor(FakeMessages(error=error)).extract(png(10, 10), "image/png")


async def test_without_an_api_key_extraction_is_disabled() -> None:
    assert isinstance(
        build_image_extractor(Settings(_env_file=None)), UnconfiguredImageDataExtractor
    )
    configured = build_image_extractor(
        Settings(_env_file=None, anthropic_api_key=SecretStr("sk-test"))
    )
    assert isinstance(configured, ClaudeImageDataExtractor)
    with pytest.raises(ImageExtractionError, match="ANTHROPIC_API_KEY"):
        await UnconfiguredImageDataExtractor().extract(b"", "image/png")


def test_extraction_json_round_trip_keeps_decimals() -> None:
    raw = extraction_to_json(SAMPLE_EXTRACTION)
    assert raw["total"] == "150.50" and raw["entries"][0]["amount"] == "120.50"
    assert json.loads(json.dumps(raw)) == raw
    assert extraction_from_json(raw) == SAMPLE_EXTRACTION
