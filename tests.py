"""Comprehensive test suite for the QR Code Scanner application.

Tests are organized by architectural layer following Clean Architecture.
All tests use the built-in unittest framework with mock objects for
isolation. No external test dependencies are required.

Usage:
    python tests.py
    python -m unittest tests -v
"""

import unittest
from datetime import datetime
from typing import List, Optional
from unittest.mock import MagicMock, patch

from domain.entities import DetectionResult, QRCode
from domain.repositories import ClipboardRepository, QRCodeRepository
from application.dtos import (
    ClearResultDTO,
    CopyResultDTO,
    DetectionResultDTO,
    QRCodeDTO,
)
from application.use_cases import (
    ClearHistoryUseCase,
    CopyCodeUseCase,
    GetCodeDetailUseCase,
    ProcessDetectionUseCase,
)
from infrastructure.repositories_impl import (
    InMemoryQRCodeRepository,
    PyperclipClipboardRepository,
)
from presentation.presenters import MainPresenter


# ===========================================================================
# Domain Layer Tests
# ===========================================================================


class TestQRCodeEntity(unittest.TestCase):
    """Tests for the QRCode domain entity."""

    def test_create_qr_code_with_data(self) -> None:
        """A QR code can be created with valid data."""
        code = QRCode(data="https://example.com")
        self.assertEqual(code.data, "https://example.com")

    def test_create_qr_code_with_all_fields(self) -> None:
        """A QR code can be created with all fields specified."""
        now = datetime.now()
        code = QRCode(
            data="test data",
            detected_at=now,
            code_type="EAN13",
            bounding_box=(10, 20, 100, 100),
        )
        self.assertEqual(code.data, "test data")
        self.assertEqual(code.detected_at, now)
        self.assertEqual(code.code_type, "EAN13")
        self.assertEqual(code.bounding_box, (10, 20, 100, 100))

    def test_qr_code_empty_data_raises_error(self) -> None:
        """Creating a QR code with empty data raises ValueError."""
        with self.assertRaises(ValueError):
            QRCode(data="")

    def test_qr_code_default_type_is_qrcode(self) -> None:
        """The default code type is QRCODE."""
        code = QRCode(data="test")
        self.assertEqual(code.code_type, "QRCODE")

    def test_qr_code_short_display_truncates(self) -> None:
        """Short display truncates long data to 50 chars with ellipsis."""
        long_data = "x" * 100
        code = QRCode(data=long_data)
        self.assertEqual(len(code.short_display), 53)  # 50 + "..."
        self.assertTrue(code.short_display.endswith("..."))

    def test_qr_code_short_display_no_truncation(self) -> None:
        """Short display does not truncate data under 50 chars."""
        short_data = "hello"
        code = QRCode(data=short_data)
        self.assertEqual(code.short_display, "hello")

    def test_qr_code_timestamp_display_format(self) -> None:
        """Timestamp display returns HH:MM:SS format."""
        fixed_time = datetime(2025, 1, 15, 14, 30, 45)
        code = QRCode(data="test", detected_at=fixed_time)
        self.assertEqual(code.timestamp_display, "14:30:45")

    def test_qr_code_equality_based_on_data(self) -> None:
        """Two QR codes with the same data are equal."""
        code1 = QRCode(data="same_data")
        code2 = QRCode(data="same_data")
        self.assertEqual(code1, code2)

    def test_qr_code_inequality_different_data(self) -> None:
        """Two QR codes with different data are not equal."""
        code1 = QRCode(data="data_a")
        code2 = QRCode(data="data_b")
        self.assertNotEqual(code1, code2)

    def test_qr_code_hash_based_on_data(self) -> None:
        """QR codes with the same data have the same hash."""
        code1 = QRCode(data="same_data")
        code2 = QRCode(data="same_data")
        self.assertEqual(hash(code1), hash(code2))

    def test_qr_code_is_frozen(self) -> None:
        """QR code is immutable (frozen dataclass)."""
        code = QRCode(data="test")
        with self.assertRaises(AttributeError):
            code.data = "modified"  # type: ignore[misc]


class TestDetectionResult(unittest.TestCase):
    """Tests for the DetectionResult domain entity."""

    def test_empty_detection_result(self) -> None:
        """Empty detection result has no detections."""
        result = DetectionResult()
        self.assertEqual(result.detection_count, 0)
        self.assertFalse(result.has_detections)

    def test_detection_result_with_codes(self) -> None:
        """Detection result correctly reports detected codes."""
        codes = (
            QRCode(data="code1"),
            QRCode(data="code2"),
        )
        result = DetectionResult(codes=codes)
        self.assertEqual(result.detection_count, 2)
        self.assertTrue(result.has_detections)

    def test_detection_result_codes_accessible(self) -> None:
        """Detection result codes are accessible."""
        code = QRCode(data="test")
        result = DetectionResult(codes=(code,))
        self.assertEqual(result.codes[0].data, "test")


# ===========================================================================
# Application Layer Tests - DTOs
# ===========================================================================


class TestQRCodeDTO(unittest.TestCase):
    """Tests for the QRCodeDTO data transfer object."""

    def test_create_dto(self) -> None:
        """A DTO can be created with all required fields."""
        dto = QRCodeDTO(
            data="test",
            short_display="test",
            timestamp="14:30:45",
            code_type="QRCODE",
            index=0,
        )
        self.assertEqual(dto.data, "test")
        self.assertEqual(dto.index, 0)

    def test_dto_is_frozen(self) -> None:
        """DTO is immutable."""
        dto = QRCodeDTO(
            data="test",
            short_display="test",
            timestamp="14:30:45",
            code_type="QRCODE",
            index=0,
        )
        with self.assertRaises(AttributeError):
            dto.data = "modified"  # type: ignore[misc]


class TestCopyResultDTO(unittest.TestCase):
    """Tests for the CopyResultDTO."""

    def test_successful_copy_result(self) -> None:
        """Successful copy result contains copied text."""
        result = CopyResultDTO(
            success=True,
            copied_text="data",
            message="Copied: data",
        )
        self.assertTrue(result.success)
        self.assertEqual(result.copied_text, "data")

    def test_failed_copy_result(self) -> None:
        """Failed copy result has no copied text."""
        result = CopyResultDTO(
            success=False,
            copied_text=None,
            message="Failed",
        )
        self.assertFalse(result.success)
        self.assertIsNone(result.copied_text)


class TestClearResultDTO(unittest.TestCase):
    """Tests for the ClearResultDTO."""

    def test_clear_result_with_items(self) -> None:
        """Clear result reports the number of cleared items."""
        result = ClearResultDTO(cleared_count=5, message="Cleared 5 code(s)")
        self.assertEqual(result.cleared_count, 5)

    def test_clear_result_empty(self) -> None:
        """Clear result for empty history reports zero."""
        result = ClearResultDTO(
            cleared_count=0, message="History is already empty."
        )
        self.assertEqual(result.cleared_count, 0)


# ===========================================================================
# Application Layer Tests - Use Cases
# ===========================================================================


class TestProcessDetectionUseCase(unittest.TestCase):
    """Tests for the ProcessDetectionUseCase."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.repository = InMemoryQRCodeRepository()
        self.use_case = ProcessDetectionUseCase(self.repository)

    def test_process_new_code(self) -> None:
        """Processing a new code adds it to the repository."""
        code = QRCode(data="new_code")
        result = DetectionResult(codes=(code,))

        dto = self.use_case.execute(result)

        self.assertEqual(dto.new_count, 1)
        self.assertEqual(dto.total_count, 1)
        self.assertEqual(len(dto.new_codes), 1)
        self.assertEqual(dto.new_codes[0].data, "new_code")

    def test_process_duplicate_code(self) -> None:
        """Processing a duplicate code does not add it again."""
        code = QRCode(data="duplicate")
        result = DetectionResult(codes=(code,))

        self.use_case.execute(result)
        dto = self.use_case.execute(result)

        self.assertEqual(dto.new_count, 0)
        self.assertEqual(dto.total_count, 1)

    def test_process_multiple_codes(self) -> None:
        """Processing multiple codes in one frame adds all new ones."""
        codes = (
            QRCode(data="code_a"),
            QRCode(data="code_b"),
        )
        result = DetectionResult(codes=codes)

        dto = self.use_case.execute(result)

        self.assertEqual(dto.new_count, 2)
        self.assertEqual(dto.total_count, 2)

    def test_process_empty_detection(self) -> None:
        """Processing an empty detection adds nothing."""
        result = DetectionResult()

        dto = self.use_case.execute(result)

        self.assertEqual(dto.new_count, 0)
        self.assertEqual(dto.total_count, 0)

    def test_process_mixed_new_and_duplicate(self) -> None:
        """Processing a mix of new and existing codes adds only new ones."""
        code1 = QRCode(data="existing")
        self.repository.add(code1)

        codes = (
            QRCode(data="existing"),
            QRCode(data="brand_new"),
        )
        result = DetectionResult(codes=codes)

        dto = self.use_case.execute(result)

        self.assertEqual(dto.new_count, 1)
        self.assertEqual(dto.total_count, 2)
        self.assertEqual(dto.new_codes[0].data, "brand_new")


class TestCopyCodeUseCase(unittest.TestCase):
    """Tests for the CopyCodeUseCase."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.qr_repository = InMemoryQRCodeRepository()
        self.clipboard_repository = MagicMock(spec=ClipboardRepository)
        self.use_case = CopyCodeUseCase(
            self.qr_repository, self.clipboard_repository
        )

    def test_copy_existing_code(self) -> None:
        """Copying an existing code succeeds."""
        self.qr_repository.add(QRCode(data="copy_me"))
        self.clipboard_repository.copy.return_value = True

        result = self.use_case.execute(0)

        self.assertTrue(result.success)
        self.assertEqual(result.copied_text, "copy_me")
        self.clipboard_repository.copy.assert_called_once_with("copy_me")

    def test_copy_invalid_index(self) -> None:
        """Copying at an invalid index fails gracefully."""
        result = self.use_case.execute(99)

        self.assertFalse(result.success)
        self.assertIsNone(result.copied_text)

    def test_copy_clipboard_failure(self) -> None:
        """Clipboard failure is reported correctly."""
        self.qr_repository.add(QRCode(data="test"))
        self.clipboard_repository.copy.return_value = False

        result = self.use_case.execute(0)

        self.assertFalse(result.success)
        self.assertIn("Failed", result.message)


class TestGetCodeDetailUseCase(unittest.TestCase):
    """Tests for the GetCodeDetailUseCase."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.repository = InMemoryQRCodeRepository()
        self.use_case = GetCodeDetailUseCase(self.repository)

    def test_get_existing_code_detail(self) -> None:
        """Getting details of an existing code succeeds."""
        self.repository.add(QRCode(data="detail_test"))

        dto = self.use_case.execute(0)

        self.assertEqual(dto.data, "detail_test")
        self.assertEqual(dto.index, 0)

    def test_get_invalid_index_raises(self) -> None:
        """Getting details at an invalid index raises IndexError."""
        with self.assertRaises(IndexError):
            self.use_case.execute(0)

    def test_get_code_preserves_type(self) -> None:
        """Code type is preserved in the DTO."""
        self.repository.add(QRCode(data="test", code_type="EAN13"))

        dto = self.use_case.execute(0)

        self.assertEqual(dto.code_type, "EAN13")


class TestClearHistoryUseCase(unittest.TestCase):
    """Tests for the ClearHistoryUseCase."""

    def setUp(self) -> None:
        """Set up test fixtures."""
        self.repository = InMemoryQRCodeRepository()
        self.use_case = ClearHistoryUseCase(self.repository)

    def test_clear_with_codes(self) -> None:
        """Clearing with stored codes removes them all."""
        self.repository.add(QRCode(data="a"))
        self.repository.add(QRCode(data="b"))
        self.repository.add(QRCode(data="c"))

        result = self.use_case.execute()

        self.assertEqual(result.cleared_count, 3)
        self.assertIn("3", result.message)
        self.assertEqual(self.repository.count(), 0)

    def test_clear_empty_history(self) -> None:
        """Clearing an empty history reports zero cleared."""
        result = self.use_case.execute()

        self.assertEqual(result.cleared_count, 0)
        self.assertIn("empty", result.message)


# ===========================================================================
# Infrastructure Layer Tests
# ===========================================================================


class TestInMemoryQRCodeRepository(unittest.TestCase):
    """Tests for the InMemoryQRCodeRepository."""

    def setUp(self) -> None:
        """Set up a fresh repository for each test."""
        self.repo = InMemoryQRCodeRepository()

    def test_add_new_code_returns_true(self) -> None:
        """Adding a new code returns True."""
        result = self.repo.add(QRCode(data="new"))
        self.assertTrue(result)

    def test_add_duplicate_returns_false(self) -> None:
        """Adding a duplicate code returns False."""
        self.repo.add(QRCode(data="dup"))
        result = self.repo.add(QRCode(data="dup"))
        self.assertFalse(result)

    def test_get_all_returns_all_codes(self) -> None:
        """get_all returns all stored codes."""
        self.repo.add(QRCode(data="a"))
        self.repo.add(QRCode(data="b"))

        codes = self.repo.get_all()

        self.assertEqual(len(codes), 2)
        self.assertEqual(codes[0].data, "a")
        self.assertEqual(codes[1].data, "b")

    def test_get_all_returns_copy(self) -> None:
        """get_all returns a copy, not the internal list."""
        self.repo.add(QRCode(data="test"))
        codes = self.repo.get_all()
        codes.clear()
        self.assertEqual(self.repo.count(), 1)

    def test_get_by_index_valid(self) -> None:
        """get_by_index returns the code at the given index."""
        self.repo.add(QRCode(data="first"))
        self.repo.add(QRCode(data="second"))

        code = self.repo.get_by_index(1)

        self.assertIsNotNone(code)
        self.assertEqual(code.data, "second")

    def test_get_by_index_invalid_returns_none(self) -> None:
        """get_by_index returns None for invalid index."""
        self.assertIsNone(self.repo.get_by_index(0))
        self.assertIsNone(self.repo.get_by_index(-1))

    def test_clear_removes_all(self) -> None:
        """clear removes all codes and returns the count."""
        self.repo.add(QRCode(data="a"))
        self.repo.add(QRCode(data="b"))

        count = self.repo.clear()

        self.assertEqual(count, 2)
        self.assertEqual(self.repo.count(), 0)

    def test_count_tracks_correctly(self) -> None:
        """count returns the correct number of stored codes."""
        self.assertEqual(self.repo.count(), 0)
        self.repo.add(QRCode(data="one"))
        self.assertEqual(self.repo.count(), 1)
        self.repo.add(QRCode(data="two"))
        self.assertEqual(self.repo.count(), 2)

    def test_contains_existing_data(self) -> None:
        """contains returns True for existing data."""
        self.repo.add(QRCode(data="exists"))
        self.assertTrue(self.repo.contains("exists"))

    def test_contains_missing_data(self) -> None:
        """contains returns False for non-existing data."""
        self.assertFalse(self.repo.contains("missing"))


class TestPyperclipClipboardRepository(unittest.TestCase):
    """Tests for the PyperclipClipboardRepository."""

    @patch("pyperclip.copy")
    def test_copy_success(self, mock_copy: MagicMock) -> None:
        """Successful copy returns True."""
        repo = PyperclipClipboardRepository()
        result = repo.copy("test text")

        self.assertTrue(result)
        mock_copy.assert_called_once_with("test text")

    @patch("pyperclip.copy", side_effect=Exception("no clipboard"))
    def test_copy_failure_returns_false(self, mock_copy: MagicMock) -> None:
        """Copy failure returns False."""
        repo = PyperclipClipboardRepository()
        result = repo.copy("test")

        self.assertFalse(result)


# ===========================================================================
# Presentation Layer Tests
# ===========================================================================


class TestMainPresenter(unittest.TestCase):
    """Tests for the MainPresenter."""

    def setUp(self) -> None:
        """Set up presenter with mock use cases."""
        self.mock_process = MagicMock(spec=ProcessDetectionUseCase)
        self.mock_copy = MagicMock(spec=CopyCodeUseCase)
        self.mock_detail = MagicMock(spec=GetCodeDetailUseCase)
        self.mock_clear = MagicMock(spec=ClearHistoryUseCase)

        self.presenter = MainPresenter(
            process_detection=self.mock_process,
            copy_code=self.mock_copy,
            get_code_detail=self.mock_detail,
            clear_history=self.mock_clear,
        )

        # Set up mock callbacks
        self.codes_updated = MagicMock()
        self.code_selected = MagicMock()
        self.status_changed = MagicMock()
        self.selection_cleared = MagicMock()

        self.presenter.set_codes_updated_callback(self.codes_updated)
        self.presenter.set_code_selected_callback(self.code_selected)
        self.presenter.set_status_changed_callback(self.status_changed)
        self.presenter.set_selection_cleared_callback(self.selection_cleared)

    def test_handle_detection_with_new_codes(self) -> None:
        """Detection with new codes updates the codes list."""
        new_dto = QRCodeDTO(
            data="detected",
            short_display="detected",
            timestamp="12:00:00",
            code_type="QRCODE",
            index=0,
        )
        self.mock_process.execute.return_value = DetectionResultDTO(
            new_codes=[new_dto],
            total_count=1,
            new_count=1,
        )

        detection = DetectionResult(codes=(QRCode(data="detected"),))
        self.presenter.handle_detection(detection)

        self.codes_updated.assert_called_once()
        self.status_changed.assert_called_once()

    def test_handle_detection_no_new_codes(self) -> None:
        """Detection with no new codes does not update the list."""
        self.mock_process.execute.return_value = DetectionResultDTO(
            new_codes=[],
            total_count=1,
            new_count=0,
        )

        detection = DetectionResult(codes=(QRCode(data="dup"),))
        self.presenter.handle_detection(detection)

        self.codes_updated.assert_not_called()

    def test_handle_code_selection(self) -> None:
        """Selecting a code calls the detail use case."""
        detail_dto = QRCodeDTO(
            data="detail",
            short_display="detail",
            timestamp="12:00:00",
            code_type="QRCODE",
            index=0,
        )
        self.mock_detail.execute.return_value = detail_dto

        self.presenter.handle_code_selection(0)

        self.mock_detail.execute.assert_called_once_with(0)
        self.code_selected.assert_called_once_with(detail_dto)
        self.assertEqual(self.presenter.selected_index, 0)

    def test_handle_copy_with_selection(self) -> None:
        """Copy with a selected code calls the copy use case."""
        # First select a code
        self.mock_detail.execute.return_value = QRCodeDTO(
            data="x", short_display="x", timestamp="00:00:00",
            code_type="QRCODE", index=0,
        )
        self.presenter.handle_code_selection(0)

        self.mock_copy.execute.return_value = CopyResultDTO(
            success=True, copied_text="x", message="Copied: x"
        )

        self.presenter.handle_copy()

        self.mock_copy.execute.assert_called_once_with(0)

    def test_handle_copy_without_selection(self) -> None:
        """Copy without selection shows a status message."""
        self.presenter.handle_copy()

        self.status_changed.assert_called()
        self.mock_copy.execute.assert_not_called()

    def test_handle_clear(self) -> None:
        """Clear calls the clear use case and resets state."""
        self.mock_clear.execute.return_value = ClearResultDTO(
            cleared_count=2, message="Cleared 2 code(s) from history."
        )

        self.presenter.handle_clear()

        self.mock_clear.execute.assert_called_once()
        self.codes_updated.assert_called_once()
        self.selection_cleared.assert_called_once()
        self.status_changed.assert_called_once()
        self.assertEqual(self.presenter.codes, [])

    def test_camera_active_property(self) -> None:
        """Camera active property can be set and read."""
        self.assertFalse(self.presenter.camera_active)
        self.presenter.camera_active = True
        self.assertTrue(self.presenter.camera_active)


# ===========================================================================
# Integration Tests
# ===========================================================================


class TestDetectionWorkflow(unittest.TestCase):
    """Integration tests for the full detection workflow."""

    def setUp(self) -> None:
        """Set up a full workflow with real repository."""
        self.repository = InMemoryQRCodeRepository()
        self.process_use_case = ProcessDetectionUseCase(self.repository)

    def test_full_detection_cycle(self) -> None:
        """Test a complete detection-store-retrieve cycle."""
        # Detect codes
        codes = (QRCode(data="url1"), QRCode(data="url2"))
        detection = DetectionResult(codes=codes)
        result = self.process_use_case.execute(detection)

        self.assertEqual(result.new_count, 2)
        self.assertEqual(result.total_count, 2)

        # Verify stored
        stored = self.repository.get_all()
        self.assertEqual(len(stored), 2)
        self.assertEqual(stored[0].data, "url1")

    def test_duplicate_detection_cycle(self) -> None:
        """Test that duplicates are properly handled across frames."""
        code = QRCode(data="repeat")

        # First frame
        result1 = self.process_use_case.execute(
            DetectionResult(codes=(code,))
        )
        self.assertEqual(result1.new_count, 1)

        # Second frame (same code)
        result2 = self.process_use_case.execute(
            DetectionResult(codes=(code,))
        )
        self.assertEqual(result2.new_count, 0)
        self.assertEqual(result2.total_count, 1)

    def test_clear_and_re_detect(self) -> None:
        """Test clearing history and re-detecting the same code."""
        code = QRCode(data="reusable")

        # Detect
        self.process_use_case.execute(DetectionResult(codes=(code,)))
        self.assertEqual(self.repository.count(), 1)

        # Clear
        clear_use_case = ClearHistoryUseCase(self.repository)
        clear_result = clear_use_case.execute()
        self.assertEqual(clear_result.cleared_count, 1)
        self.assertEqual(self.repository.count(), 0)

        # Re-detect
        result = self.process_use_case.execute(
            DetectionResult(codes=(code,))
        )
        self.assertEqual(result.new_count, 1)

    def test_copy_workflow(self) -> None:
        """Test the full detect-select-copy workflow."""
        # Detect
        self.process_use_case.execute(
            DetectionResult(codes=(QRCode(data="copy_target"),))
        )

        # Get detail
        detail_use_case = GetCodeDetailUseCase(self.repository)
        detail = detail_use_case.execute(0)
        self.assertEqual(detail.data, "copy_target")

        # Copy (with mock clipboard)
        mock_clipboard = MagicMock(spec=ClipboardRepository)
        mock_clipboard.copy.return_value = True
        copy_use_case = CopyCodeUseCase(self.repository, mock_clipboard)
        copy_result = copy_use_case.execute(0)

        self.assertTrue(copy_result.success)
        self.assertEqual(copy_result.copied_text, "copy_target")


# ===========================================================================
# Container Tests
# ===========================================================================


class TestContainer(unittest.TestCase):
    """Tests for the dependency injection container."""

    def test_container_creates_repository(self) -> None:
        """Container creates a QR code repository."""
        from infrastructure.container import Container

        container = Container()
        repo = container.qr_repository
        self.assertIsInstance(repo, InMemoryQRCodeRepository)

    def test_container_returns_same_repository(self) -> None:
        """Container returns the same repository instance."""
        from infrastructure.container import Container

        container = Container()
        repo1 = container.qr_repository
        repo2 = container.qr_repository
        self.assertIs(repo1, repo2)

    def test_container_creates_use_cases(self) -> None:
        """Container creates all use cases."""
        from infrastructure.container import Container

        container = Container()

        self.assertIsInstance(
            container.process_detection_use_case, ProcessDetectionUseCase
        )
        self.assertIsInstance(container.copy_code_use_case, CopyCodeUseCase)
        self.assertIsInstance(
            container.get_code_detail_use_case, GetCodeDetailUseCase
        )
        self.assertIsInstance(
            container.clear_history_use_case, ClearHistoryUseCase
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
