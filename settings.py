from pydantic_settings import BaseSettings


class RecognitionSettings(BaseSettings):
    vehicle_model_path: str = "yolov8n.pt"
    vehicle_confidence_threshold: float = 0.5
    vehicle_bbox_min_area_ratio: float = 0.01
    vehicle_crop_margin_ratio: float = 0.08
    plate_confidence_threshold: float = 0.6
    ocr_fallback_full_image_enabled: bool = True
    model_version: str = "recognition-v1"

    model_config = {"env_prefix": "RECOGNITION_"}


settings = RecognitionSettings()
