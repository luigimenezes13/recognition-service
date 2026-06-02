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

## Subir como servico (macOS / launchd)

No macOS o equivalente do `systemctl` e o `launchd` com arquivo `.plist`. Use **LaunchAgent** (sem `sudo`, roda na sessao do usuario).

> Aviso TCC: o launchd nao tem acesso a `~/Desktop`, `~/Documents` e `~/Downloads` por padrao. Mantenha o projeto fora dessas pastas (ex.: `~/Projects/TCC/recognition-service`), senao o servico falha com `PermissionError: Operation not permitted`.

Pre-requisitos:

```bash
brew install python@3.11
cd ~/Projects/TCC/recognition-service
/opt/homebrew/bin/python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
mkdir -p ~/Library/Logs/recognition
```

Crie `~/Library/LaunchAgents/com.tcc.recognition.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.tcc.recognition</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/SEU_USUARIO/Projects/TCC/recognition-service/.venv/bin/uvicorn</string>
        <string>main:get_app</string>
        <string>--factory</string>
        <string>--host</string><string>0.0.0.0</string>
        <string>--port</string><string>9000</string>
    </array>
    <key>WorkingDirectory</key><string>/Users/SEU_USUARIO/Projects/TCC/recognition-service</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key><string>/Users/SEU_USUARIO/Projects/TCC/recognition-service/.venv/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
        <key>RECOGNITION_VEHICLE_MODEL_PATH</key><string>/Users/SEU_USUARIO/Projects/TCC/recognition-service/yolov8n.pt</string>
        <key>RECOGNITION_VEHICLE_CONFIDENCE_THRESHOLD</key><string>0.5</string>
        <key>RECOGNITION_PLATE_CONFIDENCE_THRESHOLD</key><string>0.6</string>
        <key>RECOGNITION_MODEL_VERSION</key><string>recognition-v1</string>
    </dict>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><true/>
    <key>ThrottleInterval</key><integer>5</integer>
    <key>StandardOutPath</key><string>/Users/SEU_USUARIO/Library/Logs/recognition/stdout.log</string>
    <key>StandardErrorPath</key><string>/Users/SEU_USUARIO/Library/Logs/recognition/stderr.log</string>
    <key>ProcessType</key><string>Interactive</string>
</dict>
</plist>
```

Operacao (mapeamento direto do `systemctl`):

```bash
plutil -lint ~/Library/LaunchAgents/com.tcc.recognition.plist
launchctl bootstrap gui/$UID ~/Library/LaunchAgents/com.tcc.recognition.plist   # = systemctl enable + start
launchctl print     gui/$UID/com.tcc.recognition                                # = systemctl status
launchctl kickstart -k gui/$UID/com.tcc.recognition                             # = systemctl restart
launchctl bootout   gui/$UID/com.tcc.recognition                                # = systemctl disable + stop
tail -f ~/Library/Logs/recognition/stdout.log ~/Library/Logs/recognition/stderr.log   # = journalctl -fu
lsof -nP -iTCP:9000 -sTCP:LISTEN                                                # = ss -ltnp | grep :9000
curl http://127.0.0.1:9000/health
```

Esperado em `lsof`: listener em `*:9000` (nao `127.0.0.1:9000`).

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
WorkingDirectory=/home/SEU_USUARIO/Projects/TCC/recognition-service
ExecStart=/home/SEU_USUARIO/Projects/TCC/recognition-service/.venv/bin/uvicorn main:get_app --factory --host 0.0.0.0 --port 9000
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
export RECOGNITION_VEHICLE_MODEL_PATH=/home/SEU_USUARIO/Projects/TCC/recognition-service/yolov8n.pt
export RECOGNITION_VEHICLE_CONFIDENCE_THRESHOLD=0.5
export RECOGNITION_PLATE_CONFIDENCE_THRESHOLD=0.6
```

## Modelo YOLO (`yolov8n.pt`) e Git LFS

Este repositorio pode conter `yolov8n.pt` como ponteiro do Git LFS. Se o objeto LFS nao existir no remoto, o startup falha com:

- `_pickle.UnpicklingError: invalid load key, 'v'.`

### Como diagnosticar

```bash
cd ~/Projects/TCC/recognition-service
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
cd ~/Projects/TCC/recognition-service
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
