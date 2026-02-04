"""Data Transfer Objects for cross-layer communication.

DTOs provide a safe way to pass data between layers without
exposing domain entities to outer layers directly.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class QRCodeDTO:
    """Data transfer object representing a QR code for the presentation layer.

    Attributes:
        data: The full decoded content of the QR code.
        short_display: Truncated version for list display.
        timestamp: Formatted timestamp string.
        code_type: The type/format of the code.
        index: The position index in the stored list.
    """

    data: str
    short_display: str
    timestamp: str
    code_type: str
    index: int


@dataclass(frozen=True)
class DetectionResultDTO:
    """Data transfer object for detection results.

    Attributes:
        new_codes: List of newly detected QR code DTOs.
        total_count: Total number of codes in history.
        new_count: Number of new codes detected in this frame.
    """

    new_codes: List[QRCodeDTO]
    total_count: int
    new_count: int


@dataclass(frozen=True)
class CopyResultDTO:
    """Data transfer object for clipboard copy results.

    Attributes:
        success: Whether the copy operation succeeded.
        copied_text: The text that was copied, or None on failure.
        message: A user-friendly status message.
    """

    success: bool
    copied_text: Optional[str]
    message: str


@dataclass(frozen=True)
class ClearResultDTO:
    """Data transfer object for clear history results.

    Attributes:
        cleared_count: Number of codes that were removed.
        message: A user-friendly status message.
    """

    cleared_count: int
    message: str
