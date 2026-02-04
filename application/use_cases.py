"""Application use cases implementing business workflows.

Each use case represents a single user action or system operation.
Use cases orchestrate domain entities and repository interfaces.
"""

from typing import List

from domain.entities import DetectionResult, QRCode
from domain.repositories import ClipboardRepository, QRCodeRepository
from application.dtos import (
    ClearResultDTO,
    CopyResultDTO,
    DetectionResultDTO,
    QRCodeDTO,
)


class ProcessDetectionUseCase:
    """Process QR code detection results and store new codes.

    This use case takes raw detection results, filters out duplicates,
    stores new codes, and returns DTOs for the presentation layer.
    """

    def __init__(self, qr_repository: QRCodeRepository) -> None:
        """Initialize with a QR code repository.

        Args:
            qr_repository: The repository for storing detected codes.
        """
        self._repository = qr_repository

    def execute(self, detection_result: DetectionResult) -> DetectionResultDTO:
        """Process a detection result and store any new codes.

        Args:
            detection_result: The raw detection result from the camera.

        Returns:
            A DTO containing information about newly stored codes.
        """
        new_codes: List[QRCodeDTO] = []

        for code in detection_result.codes:
            was_added = self._repository.add(code)
            if was_added:
                index = self._repository.count() - 1
                dto = self._code_to_dto(code, index)
                new_codes.append(dto)

        return DetectionResultDTO(
            new_codes=new_codes,
            total_count=self._repository.count(),
            new_count=len(new_codes),
        )

    @staticmethod
    def _code_to_dto(code: QRCode, index: int) -> QRCodeDTO:
        """Convert a QRCode entity to a DTO.

        Args:
            code: The QR code entity.
            index: The index position in storage.

        Returns:
            A QRCodeDTO for the presentation layer.
        """
        return QRCodeDTO(
            data=code.data,
            short_display=code.short_display,
            timestamp=code.timestamp_display,
            code_type=code.code_type,
            index=index,
        )


class CopyCodeUseCase:
    """Copy a selected QR code's data to the system clipboard.

    This use case retrieves a code by index and copies its data
    to the clipboard via the clipboard repository.
    """

    def __init__(
        self,
        qr_repository: QRCodeRepository,
        clipboard_repository: ClipboardRepository,
    ) -> None:
        """Initialize with repositories.

        Args:
            qr_repository: The repository for retrieving codes.
            clipboard_repository: The repository for clipboard access.
        """
        self._qr_repository = qr_repository
        self._clipboard_repository = clipboard_repository

    def execute(self, index: int) -> CopyResultDTO:
        """Copy the QR code at the given index to the clipboard.

        Args:
            index: The zero-based index of the code to copy.

        Returns:
            A DTO indicating the result of the copy operation.
        """
        code = self._qr_repository.get_by_index(index)

        if code is None:
            return CopyResultDTO(
                success=False,
                copied_text=None,
                message="No code found at that position.",
            )

        success = self._clipboard_repository.copy(code.data)

        if success:
            short = code.short_display
            return CopyResultDTO(
                success=True,
                copied_text=code.data,
                message=f"Copied: {short}",
            )
        else:
            return CopyResultDTO(
                success=False,
                copied_text=None,
                message="Failed to copy to clipboard.",
            )


class GetCodeDetailUseCase:
    """Retrieve full details of a QR code by its index.

    This use case returns the complete content of a selected code
    for display in the detail area.
    """

    def __init__(self, qr_repository: QRCodeRepository) -> None:
        """Initialize with a QR code repository.

        Args:
            qr_repository: The repository for retrieving codes.
        """
        self._repository = qr_repository

    def execute(self, index: int) -> QRCodeDTO:
        """Get the full details of a QR code at the given index.

        Args:
            index: The zero-based index of the code to retrieve.

        Returns:
            A QRCodeDTO with full code details.

        Raises:
            IndexError: If no code exists at the given index.
        """
        code = self._repository.get_by_index(index)

        if code is None:
            raise IndexError(f"No QR code found at index {index}")

        return QRCodeDTO(
            data=code.data,
            short_display=code.short_display,
            timestamp=code.timestamp_display,
            code_type=code.code_type,
            index=index,
        )


class ClearHistoryUseCase:
    """Clear all stored QR codes from the history.

    This use case removes all codes from the repository
    and returns information about what was cleared.
    """

    def __init__(self, qr_repository: QRCodeRepository) -> None:
        """Initialize with a QR code repository.

        Args:
            qr_repository: The repository for clearing codes.
        """
        self._repository = qr_repository

    def execute(self) -> ClearResultDTO:
        """Clear all stored QR codes.

        Returns:
            A DTO indicating how many codes were cleared.
        """
        cleared_count = self._repository.clear()

        if cleared_count > 0:
            message = f"Cleared {cleared_count} code(s) from history."
        else:
            message = "History is already empty."

        return ClearResultDTO(
            cleared_count=cleared_count,
            message=message,
        )
