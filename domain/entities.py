"""Domain entities representing core business objects.

This module defines the pure domain models used throughout the application.
These entities have no external dependencies and contain only business logic.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Tuple


@dataclass(frozen=True)
class QRCode:
    """Represents a detected QR code with its data and metadata.

    Attributes:
        data: The decoded string content of the QR code.
        detected_at: Timestamp when the QR code was first detected.
        code_type: The type/format of the code (e.g., 'QRCODE', 'EAN13').
        bounding_box: Optional tuple of (x, y, width, height) for the
            detected code's position in the frame.
    """

    data: str
    detected_at: datetime = field(default_factory=datetime.now)
    code_type: str = "QRCODE"
    bounding_box: Optional[Tuple[int, int, int, int]] = None

    def __post_init__(self) -> None:
        """Validate the QR code data after initialization."""
        if not self.data:
            raise ValueError("QR code data cannot be empty")
        if not isinstance(self.data, str):
            raise TypeError("QR code data must be a string")

    @property
    def short_display(self) -> str:
        """Return a truncated version of the data for list display.

        Returns:
            The data truncated to 50 characters with ellipsis if needed.
        """
        max_length = 50
        if len(self.data) <= max_length:
            return self.data
        return self.data[:max_length] + "..."

    @property
    def timestamp_display(self) -> str:
        """Return a formatted timestamp string for display.

        Returns:
            The detection time formatted as HH:MM:SS.
        """
        return self.detected_at.strftime("%H:%M:%S")

    def __eq__(self, other: object) -> bool:
        """Check equality based on data content only."""
        if not isinstance(other, QRCode):
            return NotImplemented
        return self.data == other.data

    def __hash__(self) -> int:
        """Hash based on data content only."""
        return hash(self.data)


@dataclass(frozen=True)
class DetectionResult:
    """Represents the result of a QR code detection attempt.

    Attributes:
        codes: Tuple of QRCode objects detected in a single frame.
        frame_timestamp: When the frame was captured.
        detection_count: Total number of codes detected in this frame.
    """

    codes: Tuple[QRCode, ...] = ()
    frame_timestamp: datetime = field(default_factory=datetime.now)

    @property
    def detection_count(self) -> int:
        """Return the number of codes detected.

        Returns:
            The count of detected QR codes.
        """
        return len(self.codes)

    @property
    def has_detections(self) -> bool:
        """Check if any codes were detected.

        Returns:
            True if at least one code was detected.
        """
        return len(self.codes) > 0
