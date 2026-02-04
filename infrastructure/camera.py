"""Camera management and QR code detection.

This module handles camera access via OpenCV and QR code
detection via pyzbar. It runs the camera capture in a
separate thread to avoid blocking the UI.
"""

import logging
import threading
import time
from datetime import datetime
from typing import Callable, Optional, Tuple

import cv2
import numpy as np

from domain.entities import DetectionResult, QRCode

logger = logging.getLogger(__name__)

# Type alias for the detection callback
DetectionCallback = Callable[[DetectionResult, np.ndarray], None]


class CameraManager:
    """Manages camera access and QR code detection.

    Handles opening/closing the camera, capturing frames,
    detecting QR codes, and notifying listeners of results.
    The capture loop runs in a dedicated thread.
    """

    DEFAULT_CAMERA_INDEX: int = 0
    DEFAULT_FRAME_WIDTH: int = 640
    DEFAULT_FRAME_HEIGHT: int = 480
    TARGET_FPS: int = 30
    FRAME_INTERVAL: float = 1.0 / TARGET_FPS

    def __init__(
        self,
        camera_index: int = DEFAULT_CAMERA_INDEX,
        frame_width: int = DEFAULT_FRAME_WIDTH,
        frame_height: int = DEFAULT_FRAME_HEIGHT,
    ) -> None:
        """Initialize the camera manager.

        Args:
            camera_index: The index of the camera device to use.
            frame_width: Desired frame width in pixels.
            frame_height: Desired frame height in pixels.
        """
        self._camera_index = camera_index
        self._frame_width = frame_width
        self._frame_height = frame_height

        self._capture: Optional[cv2.VideoCapture] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()

        self._on_detection: Optional[DetectionCallback] = None
        self._on_frame: Optional[Callable[[np.ndarray], None]] = None
        self._on_error: Optional[Callable[[str], None]] = None

    @property
    def is_running(self) -> bool:
        """Check if the camera is currently active.

        Returns:
            True if the camera capture loop is running.
        """
        return self._running

    def set_detection_callback(self, callback: DetectionCallback) -> None:
        """Set the callback for QR code detection events.

        Args:
            callback: Function called with (DetectionResult, frame) when
                QR codes are detected.
        """
        self._on_detection = callback

    def set_frame_callback(self, callback: Callable[[np.ndarray], None]) -> None:
        """Set the callback for new frame events.

        Args:
            callback: Function called with each captured frame.
        """
        self._on_frame = callback

    def set_error_callback(self, callback: Callable[[str], None]) -> None:
        """Set the callback for error events.

        Args:
            callback: Function called with an error message string.
        """
        self._on_error = callback

    def start(self) -> bool:
        """Start the camera capture and detection loop.

        Returns:
            True if the camera started successfully, False otherwise.
        """
        if self._running:
            logger.warning("Camera is already running")
            return True

        try:
            self._capture = cv2.VideoCapture(self._camera_index)
            if not self._capture.isOpened():
                error_msg = (
                    f"Failed to open camera at index {self._camera_index}"
                )
                logger.error(error_msg)
                if self._on_error:
                    self._on_error(error_msg)
                return False

            self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, self._frame_width)
            self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self._frame_height)

            self._running = True
            self._thread = threading.Thread(
                target=self._capture_loop,
                daemon=True,
                name="CameraThread",
            )
            self._thread.start()
            logger.info("Camera started successfully")
            return True

        except Exception as e:
            error_msg = f"Camera initialization error: {e}"
            logger.error(error_msg)
            if self._on_error:
                self._on_error(error_msg)
            self._running = False
            return False

    def stop(self) -> None:
        """Stop the camera capture and release resources."""
        self._running = False

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

        with self._lock:
            if self._capture and self._capture.isOpened():
                self._capture.release()
                self._capture = None

        logger.info("Camera stopped")

    def _capture_loop(self) -> None:
        """Main capture loop running in a dedicated thread.

        Continuously captures frames, detects QR codes, and
        notifies registered callbacks.
        """
        while self._running:
            loop_start = time.time()

            try:
                with self._lock:
                    if self._capture is None or not self._capture.isOpened():
                        break
                    ret, frame = self._capture.read()

                if not ret or frame is None:
                    logger.warning("Failed to read frame from camera")
                    continue

                # Notify frame callback
                if self._on_frame:
                    self._on_frame(frame)

                # Detect QR codes
                detection_result = self._detect_codes(frame)

                if detection_result.has_detections and self._on_detection:
                    self._on_detection(detection_result, frame)

            except Exception as e:
                logger.error("Error in capture loop: %s", e)
                if self._on_error:
                    self._on_error(f"Capture error: {e}")

            # Frame rate control
            elapsed = time.time() - loop_start
            sleep_time = max(0, self.FRAME_INTERVAL - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)

        logger.debug("Capture loop ended")

    def _detect_codes(self, frame: np.ndarray) -> DetectionResult:
        """Detect QR codes in the given frame.

        Args:
            frame: The OpenCV image frame to scan.

        Returns:
            A DetectionResult containing any detected codes.
        """
        try:
            from pyzbar import pyzbar

            decoded_objects = pyzbar.decode(frame)
            codes = []

            for obj in decoded_objects:
                try:
                    data = obj.data.decode("utf-8")
                    rect = obj.rect
                    bounding_box = (rect.left, rect.top, rect.width, rect.height)
                    code_type = obj.type

                    qr_code = QRCode(
                        data=data,
                        detected_at=datetime.now(),
                        code_type=code_type,
                        bounding_box=bounding_box,
                    )
                    codes.append(qr_code)
                except (UnicodeDecodeError, ValueError) as e:
                    logger.warning("Failed to decode QR data: %s", e)

            return DetectionResult(
                codes=tuple(codes),
                frame_timestamp=datetime.now(),
            )

        except ImportError:
            logger.error("pyzbar library not available")
            return DetectionResult()
        except Exception as e:
            logger.error("Detection error: %s", e)
            return DetectionResult()

    @staticmethod
    def draw_detection_overlay(
        frame: np.ndarray,
        bounding_box: Tuple[int, int, int, int],
        label: str = "",
    ) -> np.ndarray:
        """Draw a rectangle and label over a detected QR code.

        Args:
            frame: The frame to draw on (modified in place).
            bounding_box: Tuple of (x, y, width, height).
            label: Optional text label to draw above the box.

        Returns:
            The frame with the overlay drawn.
        """
        x, y, w, h = bounding_box
        color = (0, 255, 0)  # Green
        thickness = 2

        cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)

        if label:
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.5
            text_size = cv2.getTextSize(label, font, font_scale, 1)[0]
            text_y = max(y - 10, text_size[1] + 5)
            cv2.putText(frame, label, (x, text_y), font, font_scale, color, 1)

        return frame
