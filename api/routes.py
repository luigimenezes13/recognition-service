import logging

from fastapi import APIRouter

from api.recognition_contract import (
    FramePresenceRequest,
    FramePresenceResponse,
    SpotRecognitionRequest,
    SpotRecognitionResponse,
)
from application.recognize_frame_presence import RecognizeFramePresence
from application.recognize_spot import RecognizeSpot

logger = logging.getLogger(__name__)


def build_router(
    frame_presence_use_case: RecognizeFramePresence,
    recognize_spot_use_case: RecognizeSpot,
) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    def healthcheck():
        logger.info("event=healthcheck")
        return {"status": "ok", "service": "recognition"}

    @router.post(
        "/recognition/frame-presence",
        response_model=FramePresenceResponse,
    )
    def recognize_frame_presence(request: FramePresenceRequest) -> FramePresenceResponse:
        logger.info("event=frame_presence capture_timestamp=%s", request.capture_timestamp)
        return frame_presence_use_case.execute(request)

    @router.post(
        "/recognition/spot",
        response_model=SpotRecognitionResponse,
    )
    def recognize_spot(request: SpotRecognitionRequest) -> SpotRecognitionResponse:
        logger.info(
            "event=spot_recognition spot_id=%s capture_timestamp=%s",
            request.spot_id,
            request.capture_timestamp,
        )
        return recognize_spot_use_case.execute(request)

    return router
