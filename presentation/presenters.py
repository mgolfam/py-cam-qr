"""Presenters for managing UI state and coordinating user actions.

Presenters act as the intermediary between the UI views and the
application use cases. They hold the current UI state and translate
user actions into use case calls.
"""

import logging
from typing import Callable, List, Optional

from application.dtos import QRCodeDTO
from application.use_cases import (
    ClearHistoryUseCase,
    CopyCodeUseCase,
    GetCodeDetailUseCase,
    ProcessDetectionUseCase,
)
from domain.entities import DetectionResult

logger = logging.getLogger(__name__)


class MainPresenter:
    """Presenter for the main application window.

    Manages the state of detected QR codes, coordinates between
    the view and use cases, and handles user interactions.
    """

    def __init__(
        self,
        process_detection: ProcessDetectionUseCase,
        copy_code: CopyCodeUseCase,
        get_code_detail: GetCodeDetailUseCase,
        clear_history: ClearHistoryUseCase,
    ) -> None:
        """Initialize with use case instances.

        Args:
            process_detection: Use case for processing detections.
            copy_code: Use case for copying codes to clipboard.
            get_code_detail: Use case for retrieving code details.
            clear_history: Use case for clearing history.
        """
        self._process_detection = process_detection
        self._copy_code = copy_code
        self._get_code_detail = get_code_detail
        self._clear_history = clear_history

        self._codes: List[QRCodeDTO] = []
        self._selected_index: Optional[int] = None
        self._camera_active = False

        # View callbacks
        self._on_codes_updated: Optional[Callable[[List[QRCodeDTO]], None]] = None
        self._on_code_selected: Optional[Callable[[QRCodeDTO], None]] = None
        self._on_status_changed: Optional[Callable[[str], None]] = None
        self._on_selection_cleared: Optional[Callable[[], None]] = None

    @property
    def codes(self) -> List[QRCodeDTO]:
        """Get the current list of detected QR code DTOs.

        Returns:
            A copy of the current codes list.
        """
        return list(self._codes)

    @property
    def selected_index(self) -> Optional[int]:
        """Get the currently selected code index.

        Returns:
            The selected index, or None if nothing is selected.
        """
        return self._selected_index

    @property
    def camera_active(self) -> bool:
        """Check if the camera is currently active.

        Returns:
            True if camera is running.
        """
        return self._camera_active

    @camera_active.setter
    def camera_active(self, value: bool) -> None:
        """Set the camera active state.

        Args:
            value: The new camera state.
        """
        self._camera_active = value

    def set_codes_updated_callback(
        self, callback: Callable[[List[QRCodeDTO]], None]
    ) -> None:
        """Set callback for when the codes list changes.

        Args:
            callback: Function called with the updated codes list.
        """
        self._on_codes_updated = callback

    def set_code_selected_callback(
        self, callback: Callable[[QRCodeDTO], None]
    ) -> None:
        """Set callback for when a code is selected.

        Args:
            callback: Function called with the selected code DTO.
        """
        self._on_code_selected = callback

    def set_status_changed_callback(
        self, callback: Callable[[str], None]
    ) -> None:
        """Set callback for status message changes.

        Args:
            callback: Function called with the status message.
        """
        self._on_status_changed = callback

    def set_selection_cleared_callback(
        self, callback: Callable[[], None]
    ) -> None:
        """Set callback for when selection is cleared.

        Args:
            callback: Function called when selection is cleared.
        """
        self._on_selection_cleared = callback

    def handle_detection(self, detection_result: DetectionResult) -> None:
        """Process a detection result from the camera.

        Args:
            detection_result: The raw detection result to process.
        """
        try:
            result_dto = self._process_detection.execute(detection_result)

            if result_dto.new_count > 0:
                self._codes.extend(result_dto.new_codes)

                if self._on_codes_updated:
                    self._on_codes_updated(self._codes)

                if self._on_status_changed:
                    self._on_status_changed(
                        f"Detected {result_dto.total_count} code(s) total"
                    )

        except Exception as e:
            logger.error("Error processing detection: %s", e)

    def handle_code_selection(self, index: int) -> None:
        """Handle when a user selects a code from the list.

        Args:
            index: The index of the selected code in the list.
        """
        try:
            code_dto = self._get_code_detail.execute(index)
            self._selected_index = index

            if self._on_code_selected:
                self._on_code_selected(code_dto)

        except IndexError:
            logger.warning("Invalid code index selected: %d", index)
        except Exception as e:
            logger.error("Error selecting code: %s", e)

    def handle_copy(self) -> None:
        """Handle the copy to clipboard action."""
        if self._selected_index is None:
            if self._on_status_changed:
                self._on_status_changed("No code selected to copy.")
            return

        try:
            result = self._copy_code.execute(self._selected_index)

            if self._on_status_changed:
                self._on_status_changed(result.message)

        except Exception as e:
            logger.error("Error copying code: %s", e)
            if self._on_status_changed:
                self._on_status_changed(f"Copy error: {e}")

    def handle_clear(self) -> None:
        """Handle the clear history action."""
        try:
            result = self._clear_history.execute()

            self._codes.clear()
            self._selected_index = None

            if self._on_codes_updated:
                self._on_codes_updated(self._codes)

            if self._on_selection_cleared:
                self._on_selection_cleared()

            if self._on_status_changed:
                self._on_status_changed(result.message)

        except Exception as e:
            logger.error("Error clearing history: %s", e)
            if self._on_status_changed:
                self._on_status_changed(f"Clear error: {e}")
