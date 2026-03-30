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

Health check:

```bash
curl http://127.0.0.1:9000/health
```

## Subir como servico (WSL/Linux)

Crie o unit file:

```bash
sudo tee /etc/systemd/system/recognition.service >/dev/null <<'EOF'
[Unit]
Description=LPR Recognition API
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=SEU_USUARIO
Group=SEU_USUARIO
WorkingDirectory=/home/SEU_USUARIO/tcc/recognition-service
ExecStart=/home/SEU_USUARIO/tcc/recognition-service/.venv/bin/uvicorn main:get_app --factory --host 0.0.0.0 --port 9000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
```

Ative e valide:

```bash
sudo systemctl daemon-reload
sudo systemctl enable recognition.service
sudo systemctl restart recognition.service
sudo systemctl status recognition.service --no-pager -l
ss -ltnp | grep ':9000'
```

Esperado no `ss`: listener em `0.0.0.0:9000` (nao `127.0.0.1:9000`).

## Variaveis de ambiente

- `RECOGNITION_VEHICLE_MODEL_PATH` (default: `yolov8n.pt`)
- `RECOGNITION_VEHICLE_CONFIDENCE_THRESHOLD` (default: `0.5`)
- `RECOGNITION_PLATE_CONFIDENCE_THRESHOLD` (default: `0.6`)
- `RECOGNITION_MODEL_VERSION` (default: `recognition-v1`)

Exemplo:

```bash
export RECOGNITION_VEHICLE_MODEL_PATH=/home/SEU_USUARIO/tcc/recognition-service/yolov8n.pt
export RECOGNITION_VEHICLE_CONFIDENCE_THRESHOLD=0.5
export RECOGNITION_PLATE_CONFIDENCE_THRESHOLD=0.6
```

## Modelo YOLO (`yolov8n.pt`) e Git LFS

Este repositorio pode conter `yolov8n.pt` como ponteiro do Git LFS. Se o objeto LFS nao existir no remoto, o startup falha com:

- `_pickle.UnpicklingError: invalid load key, 'v'.`

### Como diagnosticar

```bash
cd ~/tcc/recognition-service
head -n 3 yolov8n.pt
```

Se aparecer algo como `version https://git-lfs.github.com/spec/v1`, o arquivo nao e o peso real.

### Tentativa via Git LFS

```bash
sudo apt install -y git-lfs
git lfs install
git lfs pull
```

Se o `git lfs pull` retornar `404 Object does not exist on the server`, baixe o modelo direto via Ultralytics:

```bash
cd ~/tcc/recognition-service
rm -f yolov8n.pt
source .venv/bin/activate
python - <<'PY'
from ultralytics import YOLO
YOLO("yolov8n.pt")
print("modelo baixado")
PY
```

Valide:

```bash
ls -lh yolov8n.pt
file yolov8n.pt
```

Depois reinicie o servico:

```bash
sudo systemctl restart recognition.service
```

## Expor para Raspberry (quando rodando no WSL)

No WSL, mantenha o `recognition.service` em `--host 0.0.0.0`.

No Windows (PowerShell como Administrador), publique a porta para a LAN:

```powershell
$wslIp = (wsl -e sh -lc "hostname -I | awk '{print `$1}'").Trim()
netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=9000
netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=9000 connectaddress=$wslIp connectport=9000
New-NetFirewallRule -DisplayName "Recognition 9000 Inbound" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 9000
```

Teste do Windows:

```powershell
curl.exe http://192.168.15.11:9000/health
```

## Endpoints

- `GET /health`
- `POST /recognition/frame-presence`
- `POST /recognition/spot`
