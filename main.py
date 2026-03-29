import logging
import sys

from fastapi import FastAPI

from api.routes import build_router
from application.recognize_frame_presence import RecognizeFramePresence
from application.recognize_spot import RecognizeSpot
from infrastructure.model_runtime import RecognitionModelRuntime

LOG_FORMAT = "%(asctime)s [service=recognition] [%(levelname)s] %(name)s - %(message)s"

logger = logging.getLogger(__name__)


def _configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )


def create_app(runtime: RecognitionModelRuntime | None = None) -> FastAPI:
    _configure_logging()
    runtime = runtime or RecognitionModelRuntime()
    frame_presence_use_case = RecognizeFramePresence(runtime)
    spot_use_case = RecognizeSpot(runtime)

    app = FastAPI(title="LPR Recognition Service", version="1.0.0")
    app.include_router(build_router(frame_presence_use_case, spot_use_case))
    return app


def get_app() -> FastAPI:
    return create_app()
