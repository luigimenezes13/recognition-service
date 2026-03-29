# Recognition Service

Servico responsavel por reconhecer presenca de veiculo e leitura de placa via OCR.

## Arquitetura

- `domain/`: regras de dominio (`DetectionResult`, `PlateReading`, normalizacao de placa)
- `application/`: casos de uso (`RecognizeFramePresence`, `RecognizeSpot`)
- `infrastructure/`: adaptadores tecnicos (YOLO, PaddleOCR, decodificacao de imagem)
- `api/`: contrato HTTP e rotas FastAPI

## Executar local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:get_app --factory --host 0.0.0.0 --port 9000
```

## Variaveis de ambiente

- `RECOGNITION_VEHICLE_MODEL_PATH` (default: `yolov8n.pt`)
- `RECOGNITION_VEHICLE_CONFIDENCE_THRESHOLD` (default: `0.5`)
- `RECOGNITION_PLATE_CONFIDENCE_THRESHOLD` (default: `0.6`)
- `RECOGNITION_MODEL_VERSION` (default: `recognition-v1`)

## Endpoints

- `GET /health`
- `POST /recognition/frame-presence`
- `POST /recognition/spot`
