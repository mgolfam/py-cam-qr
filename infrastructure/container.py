"""Dependency injection container.

This module creates and wires together all application components,
following the Composition Root pattern. All dependencies are
assembled here and passed to the objects that need them.
"""

import logging
from typing import Optional

from domain.repositories import ClipboardRepository, QRCodeRepository
from application.use_cases import (
    ClearHistoryUseCase,
    CopyCodeUseCase,
    GetCodeDetailUseCase,
    ProcessDetectionUseCase,
)
from infrastructure.camera import CameraManager
from infrastructure.repositories_impl import (
    InMemoryQRCodeRepository,
    PyperclipClipboardRepository,
)

logger = logging.getLogger(__name__)


class Container:
    """Dependency injection container that assembles and provides components.

    Acts as a composition root, creating concrete implementations
    and wiring them together. Components are lazily initialized.
    """

    def __init__(
        self,
        camera_index: int = 0,
        frame_width: int = 640,
        frame_height: int = 480,
    ) -> None:
        """Initialize the container with configuration.

        Args:
            camera_index: The camera device index.
            frame_width: Desired frame width.
            frame_height: Desired frame height.
        """
        self._camera_index = camera_index
        self._frame_width = frame_width
        self._frame_height = frame_height

        # Lazily initialized components
        self._qr_repository: Optional[QRCodeRepository] = None
        self._clipboard_repository: Optional[ClipboardRepository] = None
        self._camera_manager: Optional[CameraManager] = None

        self._process_detection: Optional[ProcessDetectionUseCase] = None
        self._copy_code: Optional[CopyCodeUseCase] = None
        self._get_code_detail: Optional[GetCodeDetailUseCase] = None
        self._clear_history: Optional[ClearHistoryUseCase] = None

        logger.debug("Container initialized")

    @property
    def qr_repository(self) -> QRCodeRepository:
        """Get the QR code repository instance.

        Returns:
            The QR code repository singleton for this container.
        """
        if self._qr_repository is None:
            self._qr_repository = InMemoryQRCodeRepository()
        return self._qr_repository

    @property
    def clipboard_repository(self) -> ClipboardRepository:
        """Get the clipboard repository instance.

        Returns:
            The clipboard repository singleton for this container.
        """
        if self._clipboard_repository is None:
            self._clipboard_repository = PyperclipClipboardRepository()
        return self._clipboard_repository

    @property
    def camera_manager(self) -> CameraManager:
        """Get the camera manager instance.

        Returns:
            The camera manager singleton for this container.
        """
        if self._camera_manager is None:
            self._camera_manager = CameraManager(
                camera_index=self._camera_index,
                frame_width=self._frame_width,
                frame_height=self._frame_height,
            )
        return self._camera_manager

    @property
    def process_detection_use_case(self) -> ProcessDetectionUseCase:
        """Get the process detection use case.

        Returns:
            The process detection use case instance.
        """
        if self._process_detection is None:
            self._process_detection = ProcessDetectionUseCase(
                qr_repository=self.qr_repository
            )
        return self._process_detection

    @property
    def copy_code_use_case(self) -> CopyCodeUseCase:
        """Get the copy code use case.

        Returns:
            The copy code use case instance.
        """
        if self._copy_code is None:
            self._copy_code = CopyCodeUseCase(
                qr_repository=self.qr_repository,
                clipboard_repository=self.clipboard_repository,
            )
        return self._copy_code

    @property
    def get_code_detail_use_case(self) -> GetCodeDetailUseCase:
        """Get the code detail use case.

        Returns:
            The get code detail use case instance.
        """
        if self._get_code_detail is None:
            self._get_code_detail = GetCodeDetailUseCase(
                qr_repository=self.qr_repository
            )
        return self._get_code_detail

    @property
    def clear_history_use_case(self) -> ClearHistoryUseCase:
        """Get the clear history use case.

        Returns:
            The clear history use case instance.
        """
        if self._clear_history is None:
            self._clear_history = ClearHistoryUseCase(
                qr_repository=self.qr_repository
            )
        return self._clear_history
