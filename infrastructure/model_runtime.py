import base64
import logging
from dataclasses import dataclass

import cv2
import numpy as np

from domain.detection_result import DetectionResult
from domain.plate_reading import PlateReading
from domain.plate_text_normalizer import PlateTextNormalizer
from settings import settings

logger = logging.getLogger(__name__)

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

try:
    from paddleocr import PaddleOCR
except ImportError:
    PaddleOCR = None

VEHICLE_CLASSES = {2, 3, 5, 7}


@dataclass(frozen=True)
class VehicleBoundingBox:
    x: int
    y: int
    width: int
    height: int
    confidence: float
    vehicle_model: str

    def area(self) -> int:
        return self.width * self.height


@dataclass(frozen=True)
class FramePresenceDetection:
    vehicle_detected: bool
    confidence: float
    plate: PlateReading | None
    vehicle_bbox: VehicleBoundingBox | None
    ocr_applied: bool
    ocr_source: str | None


def decode_image_base64(image_base64: str) -> np.ndarray:
    raw_bytes = base64.b64decode(image_base64.encode("utf-8"))
    image_array = np.frombuffer(raw_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Imagem invalida no payload base64.")
    return image


@dataclass
class RecognitionModelRuntime:
    _normalizer: PlateTextNormalizer = PlateTextNormalizer()

    def __post_init__(self):
        if YOLO is None:
            raise RuntimeError("Ultralytics YOLO nao esta instalado no ambiente.")
        if PaddleOCR is None:
            raise RuntimeError("PaddleOCR nao esta instalado no ambiente.")

        self._vehicle_model = YOLO(settings.vehicle_model_path)
        self._ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)

    def detect_frame_presence(self, frame_image: np.ndarray) -> FramePresenceDetection:
        best_vehicle_bbox = self._detect_best_vehicle(frame_image)
        if best_vehicle_bbox is None:
            return FramePresenceDetection(
                vehicle_detected=False,
                confidence=0.0,
                plate=None,
                vehicle_bbox=None,
                ocr_applied=False,
                ocr_source=None,
            )

        vehicle_crop = self._crop_vehicle_region(frame_image, best_vehicle_bbox)
        plate = self._read_plate(vehicle_crop)
        ocr_source = "vehicle_crop"
        if plate is None and settings.ocr_fallback_full_image_enabled:
            plate = self._read_plate(frame_image)
            ocr_source = "full_image_fallback"
        return FramePresenceDetection(
            vehicle_detected=True,
            confidence=best_vehicle_bbox.confidence,
            plate=plate,
            vehicle_bbox=best_vehicle_bbox,
            ocr_applied=True,
            ocr_source=ocr_source,
        )

    def detect_spot(self, spot_image: np.ndarray) -> DetectionResult:
        best_vehicle_bbox = self._detect_best_vehicle(spot_image)
        if best_vehicle_bbox is None:
            return DetectionResult(
                vehicle_detected=False,
                plate=None,
                confidence=0.0,
            )

        vehicle_crop = self._crop_vehicle_region(spot_image, best_vehicle_bbox)
        plate = self._read_plate(vehicle_crop)
        if plate is None and settings.ocr_fallback_full_image_enabled:
            plate = self._read_plate(spot_image)
        return DetectionResult(
            vehicle_detected=True,
            plate=plate,
            confidence=best_vehicle_bbox.confidence,
        )

    def _detect_best_vehicle(self, image: np.ndarray) -> VehicleBoundingBox | None:
        image_height, image_width = image.shape[:2]
        minimum_area = int(image_width * image_height * settings.vehicle_bbox_min_area_ratio)
        best_bbox: VehicleBoundingBox | None = None

        results = self._vehicle_model(image, verbose=False)
        for result in results:
            names_by_class = result.names if hasattr(result, "names") else {}
            for box in result.boxes:
                class_id = int(box.cls[0])
                confidence = float(box.conf[0])
                if class_id not in VEHICLE_CLASSES:
                    continue
                if confidence < settings.vehicle_confidence_threshold:
                    continue

                x1, y1, x2, y2 = [int(value) for value in box.xyxy[0].tolist()]
                x1 = max(0, min(x1, image_width - 1))
                y1 = max(0, min(y1, image_height - 1))
                x2 = max(0, min(x2, image_width))
                y2 = max(0, min(y2, image_height))

                width = max(0, x2 - x1)
                height = max(0, y2 - y1)
                if width == 0 or height == 0:
                    continue

                candidate_bbox = VehicleBoundingBox(
                    x=x1,
                    y=y1,
                    width=width,
                    height=height,
                    confidence=confidence,
                    vehicle_model=str(names_by_class.get(class_id, f"class-{class_id}")),
                )
                if candidate_bbox.area() < minimum_area:
                    continue
                if self._is_better_vehicle_bbox(candidate_bbox, best_bbox):
                    best_bbox = candidate_bbox

        return best_bbox

    def _is_better_vehicle_bbox(
        self,
        candidate_bbox: VehicleBoundingBox,
        current_bbox: VehicleBoundingBox | None,
    ) -> bool:
        if current_bbox is None:
            return True
        if candidate_bbox.confidence > current_bbox.confidence:
            return True
        if candidate_bbox.confidence < current_bbox.confidence:
            return False
        return candidate_bbox.area() > current_bbox.area()

    def _crop_vehicle_region(
        self,
        image: np.ndarray,
        vehicle_bbox: VehicleBoundingBox,
    ) -> np.ndarray:
        image_height, image_width = image.shape[:2]
        x_margin = int(vehicle_bbox.width * settings.vehicle_crop_margin_ratio)
        y_margin = int(vehicle_bbox.height * settings.vehicle_crop_margin_ratio)

        x1 = max(0, vehicle_bbox.x - x_margin)
        y1 = max(0, vehicle_bbox.y - y_margin)
        x2 = min(image_width, vehicle_bbox.x + vehicle_bbox.width + x_margin)
        y2 = min(image_height, vehicle_bbox.y + vehicle_bbox.height + y_margin)
        return image[y1:y2, x1:x2]

    def _read_plate(self, image: np.ndarray) -> PlateReading | None:
        results = self._ocr.ocr(image, cls=True)
        if not results or not results[0]:
            return None

        best_text = ""
        best_confidence = 0.0

        for line in results[0]:
            text = line[1][0]
            confidence = float(line[1][1])
            cleaned = self._normalizer.normalize(text)
            if not cleaned:
                continue
            if confidence > best_confidence:
                best_text = cleaned
                best_confidence = confidence

        if not best_text or best_confidence < settings.plate_confidence_threshold:
            return None
        return PlateReading(text=best_text, confidence=best_confidence)
