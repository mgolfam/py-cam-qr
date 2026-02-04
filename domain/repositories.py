"""Abstract repository interfaces for the domain layer.

This module defines the contracts that infrastructure implementations must
fulfill. Following the Dependency Inversion Principle, the domain layer
defines interfaces that outer layers implement.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from domain.entities import QRCode


class QRCodeRepository(ABC):
    """Abstract repository for QR code storage operations.

    Defines the contract for storing and retrieving detected QR codes.
    Implementations handle the actual persistence mechanism.
    """

    @abstractmethod
    def add(self, code: QRCode) -> bool:
        """Add a QR code to the repository.

        Args:
            code: The QR code to store.

        Returns:
            True if the code was added (new), False if it already existed.
        """

    @abstractmethod
    def get_all(self) -> List[QRCode]:
        """Retrieve all stored QR codes.

        Returns:
            A list of all QR codes in detection order.
        """

    @abstractmethod
    def get_by_index(self, index: int) -> Optional[QRCode]:
        """Retrieve a QR code by its index position.

        Args:
            index: The zero-based index of the code to retrieve.

        Returns:
            The QR code at the given index, or None if the index is invalid.
        """

    @abstractmethod
    def clear(self) -> int:
        """Remove all QR codes from the repository.

        Returns:
            The number of codes that were removed.
        """

    @abstractmethod
    def count(self) -> int:
        """Return the total number of stored QR codes.

        Returns:
            The count of stored codes.
        """

    @abstractmethod
    def contains(self, data: str) -> bool:
        """Check if a QR code with the given data already exists.

        Args:
            data: The QR code data string to check.

        Returns:
            True if a code with this data exists, False otherwise.
        """


class ClipboardRepository(ABC):
    """Abstract repository for clipboard operations.

    Defines the contract for system clipboard access.
    """

    @abstractmethod
    def copy(self, text: str) -> bool:
        """Copy text to the system clipboard.

        Args:
            text: The text to copy.

        Returns:
            True if the copy was successful, False otherwise.
        """
