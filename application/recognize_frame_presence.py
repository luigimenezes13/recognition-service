import time

from api.recognition_contract import FramePresenceRequest, FramePresenceResponse
from infrastructure.model_runtime import (
    RecognitionModelRuntime,
    decode_image_base64,
)
from settings import settings


class RecognizeFramePresence:
    def __init__(self, runtime: RecognitionModelRuntime):
        self._runtime = runtime

    def execute(self, request: FramePresenceRequest) -> FramePresenceResponse:
        started_at = time.perf_counter()
        image = decode_image_base64(request.frame_image_base64)
        detection = self._runtime.detect_frame_presence(image)
        latency_ms = int((time.perf_counter() - started_at) * 1000)
        return FramePresenceResponse(
            vehicle_detected=detection.vehicle_detected,
            confidence=detection.confidence,
            plate=detection.plate.text if detection.plate else None,
            plate_confidence=detection.plate.confidence if detection.plate else None,
            vehicle_model=(
                detection.vehicle_bbox.vehicle_model if detection.vehicle_bbox else None
            ),
            vehicle_bbox=(
                {
                    "x": detection.vehicle_bbox.x,
                    "y": detection.vehicle_bbox.y,
                    "width": detection.vehicle_bbox.width,
                    "height": detection.vehicle_bbox.height,
                    "confidence": detection.vehicle_bbox.confidence,
                }
                if detection.vehicle_bbox
                else None
            ),
            ocr_applied=detection.ocr_applied,
            ocr_source=detection.ocr_source,
            model_version=settings.model_version,
            latency_ms=latency_ms,
        )
