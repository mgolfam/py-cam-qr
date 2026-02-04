"""Concrete implementations of domain repository interfaces.

This module provides the actual storage and clipboard implementations
that fulfill the contracts defined in the domain layer.
"""

import logging
from typing import List, Optional

import pyperclip

from domain.entities import QRCode
from domain.repositories import ClipboardRepository, QRCodeRepository

logger = logging.getLogger(__name__)


class InMemoryQRCodeRepository(QRCodeRepository):
    """In-memory implementation of the QR code repository.

    Stores QR codes in a list during the application session.
    Data is not persisted between sessions.
    """

    def __init__(self) -> None:
        """Initialize with an empty storage list and data set."""
        self._codes: List[QRCode] = []
        self._data_set: set = set()

    def add(self, code: QRCode) -> bool:
        """Add a QR code if its data is not already stored.

        Args:
            code: The QR code to store.

        Returns:
            True if the code was added (new), False if duplicate.
        """
        if code.data in self._data_set:
            return False
        self._codes.append(code)
        self._data_set.add(code.data)
        logger.debug("Added QR code: %s", code.short_display)
        return True

    def get_all(self) -> List[QRCode]:
        """Retrieve all stored QR codes.

        Returns:
            A list copy of all stored QR codes.
        """
        return list(self._codes)

    def get_by_index(self, index: int) -> Optional[QRCode]:
        """Retrieve a QR code by index.

        Args:
            index: Zero-based index position.

        Returns:
            The QR code at that index, or None if invalid.
        """
        if 0 <= index < len(self._codes):
            return self._codes[index]
        return None

    def clear(self) -> int:
        """Remove all stored QR codes.

        Returns:
            The number of codes that were removed.
        """
        count = len(self._codes)
        self._codes.clear()
        self._data_set.clear()
        logger.debug("Cleared %d QR codes", count)
        return count

    def count(self) -> int:
        """Return the number of stored QR codes.

        Returns:
            The count of stored codes.
        """
        return len(self._codes)

    def contains(self, data: str) -> bool:
        """Check if a code with the given data exists.

        Args:
            data: The QR code data to check.

        Returns:
            True if exists, False otherwise.
        """
        return data in self._data_set


class PyperclipClipboardRepository(ClipboardRepository):
    """Clipboard implementation using the pyperclip library.

    Provides cross-platform clipboard access via pyperclip.
    """

    def copy(self, text: str) -> bool:
        """Copy text to the system clipboard using pyperclip.

        Args:
            text: The text to copy to clipboard.

        Returns:
            True if successful, False if an error occurred.
        """
        try:
            pyperclip.copy(text)
            logger.debug("Copied to clipboard: %s", text[:50])
            return True
        except Exception as e:
            logger.error("Clipboard copy failed: %s", e)
            return False
