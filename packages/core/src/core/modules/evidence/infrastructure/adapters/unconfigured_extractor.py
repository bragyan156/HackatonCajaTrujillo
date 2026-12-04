from core.modules.evidence.domain.errors import ImageExtractionError
from core.modules.evidence.domain.value_objects import ExtractedData


class UnconfiguredImageDataExtractor:
    """Used when no extraction backend is configured: every extraction fails with a clear
    message, so an advisor can still type the data in by hand."""

    async def extract(self, image: bytes, content_type: str) -> ExtractedData:
        raise ImageExtractionError(
            "Image data extraction is not configured: "
            "set IMAGE_EXTRACTION_API_KEY or ANTHROPIC_API_KEY"
        )
