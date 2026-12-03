"""``ImageDataExtractorPort`` over an OpenAI-compatible gateway (``/chat/completions``).

Used for gateways that resell Claude (and other) models behind the OpenAI request format.
Gateways may ignore ``response_format``, so the output schema is sent as a function tool
and the reply is validated here; JSON written as plain text is accepted too.
"""

import asyncio
import base64
import re
from typing import Any

import httpx
from pydantic import ValidationError as PydanticValidationError

from core.modules.evidence.domain.errors import ImageExtractionError
from core.modules.evidence.domain.value_objects import ExtractedData
from core.modules.evidence.infrastructure.adapters.claude_extractor import (
    OUTPUT_SCHEMA,
    SYSTEM_PROMPT,
    _Payload,
    prepare_image,
    to_extracted_data,
)

TOOL_NAME = "record_document"
REQUEST_TIMEOUT_SECONDS = 120.0
_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


class OpenAICompatibleImageDataExtractor:
    """Reads receipts, invoices and handwritten notebooks through an OpenAI-compatible API."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._api_key = api_key
        self._model = model
        self._client = client

    async def extract(self, image: bytes, content_type: str) -> ExtractedData:
        jpeg = await asyncio.to_thread(prepare_image, image)
        body = {
            "model": self._model,
            "max_tokens": 16000,
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": TOOL_NAME,
                        "description": "Record the data read from the document.",
                        "parameters": OUTPUT_SCHEMA,
                    },
                }
            ],
            # Some models behind gateways reject a forced tool choice; the prompt asks for it.
            "tool_choice": "auto",
            "messages": [
                {
                    "role": "system",
                    "content": f"{SYSTEM_PROMPT}\n\nAlways answer by calling the "
                    f"{TOOL_NAME} tool exactly once.",
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": "data:image/jpeg;base64,"
                                + base64.standard_b64encode(jpeg).decode("ascii")
                            },
                        },
                        {"type": "text", "text": "Extract the data from this document."},
                    ],
                },
            ],
        }
        reply = await self._post(body)
        return to_extracted_data(self._payload(reply))

    async def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._api_key}"}
        try:
            if self._client is not None:
                response = await self._client.post(self._url, json=body, headers=headers)
            else:
                async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
                    response = await client.post(self._url, json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise ImageExtractionError("Could not reach the image extraction API") from exc
        if response.status_code in (401, 403):
            raise ImageExtractionError("The image extraction API key was rejected")
        if response.status_code == 429:
            raise ImageExtractionError("The image extraction API is rate limited; retry later")
        if response.status_code >= 400:
            raise ImageExtractionError(f"The image extraction API failed ({response.status_code})")
        try:
            data: dict[str, Any] = response.json()
        except ValueError as exc:
            raise ImageExtractionError("The model returned no data") from exc
        return data

    @staticmethod
    def _payload(reply: dict[str, Any]) -> _Payload:
        choices = reply.get("choices") or []
        if not choices:
            raise ImageExtractionError("The model returned no data")
        choice = choices[0]
        finish = choice.get("finish_reason")
        if finish == "content_filter":
            raise ImageExtractionError("The model declined to read this image")
        if finish == "length":
            raise ImageExtractionError("The document has too many lines to read at once")
        message = choice.get("message") or {}
        calls = message.get("tool_calls") or []
        text = calls[0].get("function", {}).get("arguments") if calls else message.get("content")
        if not text or not str(text).strip():
            raise ImageExtractionError("The model returned no data")
        fenced = _FENCE.match(text)
        try:
            return _Payload.model_validate_json(fenced.group(1) if fenced else text)
        except PydanticValidationError as exc:
            raise ImageExtractionError("The model returned data in an unexpected shape") from exc
