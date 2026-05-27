# ComfyUI Media Adapter Backend v2

Backend nay la lop trung gian giua app cua ban va ComfyUI. Muc tieu la giu API video cu cho Chatfire, dong thoi them engine chung de chay workflow anh, video, audio bang file JSON cua ComfyUI.

Khac biet quan trong so voi ban cu: backend v2 khong tim node bang ID co dinh nua. Moi input trong workflow can duoc danh dau bang `_meta.title` dang `$...`, vi du `$prompt.value!`.

Tai lieu chi tiet ve file JSON ComfyUI nam o [docs/COMFYUI_WORKFLOW_JSON.md](docs/COMFYUI_WORKFLOW_JSON.md).

## Chay Nhanh

```powershell
cd backend_comfyui_v2
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

ComfyUI mac dinh:

```text
http://127.0.0.1:8188
```

Neu ComfyUI chay o port/host khac, sua `comfyui.base_url` va `comfyui.ws_url` trong `config.yaml`.

## Cau Truc Chinh

```text
backend_comfyui_v2/
  app/
    api/                 # Router API
    core/                # Comfy client, workflow patcher, task store, executor
    schemas/             # Pydantic request/response models
    main.py
  workflows/selfhost/    # Workflow JSON cua ComfyUI
  docs/
  config.yaml
  config.example.yaml
```

Backend cu `backend_comfyui/` khong bi thay doi.

## Config Model

File `config.yaml` quy dinh model nao chay workflow nao.

```yaml
models:
  chatfire-video-1:
    media_type: video
    workflow: workflows/selfhost/video_ltx.json
    defaults:
      fps: 24
      width: 768
      height: 1360
      duration: 6

  image-flux:
    media_type: image
    workflow: workflows/selfhost/image_flux.json
    defaults:
      width: 1024
      height: 1024

  audio-edge:
    media_type: audio
    workflow: workflows/selfhost/audio_tts_edge.json
    defaults:
      voice: vi-VN-HoaiMyNeural
      speed: 1.0

  audio-qwen3:
    media_type: audio
    workflow: workflows/selfhost/audio_qwen3_voice_design.json
    defaults:
      filename_prefix: audio/qwen3_voice
```

Khi request gui `"model": "image-flux"`, backend se doc config, lay workflow `workflows/selfhost/image_flux.json`, patch cac tag `$...`, roi queue sang ComfyUI.

## API Chinh

API cu cho Chatfire video:

```text
POST /v1/video/generations
GET  /v1/video/task/{task_id}
GET  /v1/video/file/{task_id}
```

API moi dung chung cho image/video/audio:

```text
POST /v1/media/generations
GET  /v1/media/task/{task_id}
GET  /v1/media/file/{task_id}/{artifact_id}
```

API khac:

```text
GET /v1/models
GET /health
```

## Vi Du Request

Video qua API Chatfire-compatible:

```json
{
  "model": "chatfire-video-1",
  "prompt": "a samurai walking through rain",
  "image_url": "https://example.com/input.jpg",
  "duration": 6,
  "size": "16:9"
}
```

Luu y voi API video Chatfire: neu app gui `model` khong co trong `config.yaml`, backend se fallback ve workflow cua `chatfire-video-1` de tuong thich voi app cu.

Tao anh:

```json
{
  "model": "image-flux",
  "prompt": "a cinematic cyberpunk city",
  "width": 1024,
  "height": 1024
}
```

Tao audio/TTS:

```json
{
  "model": "audio-edge",
  "text": "Xin chao, day la giong noi thu nghiem",
  "voice": "vi-VN-HoaiMyNeural",
  "speed": 1.0
}
```

Tao audio bang Qwen3 VoiceDesign:

```json
{
  "model": "audio-qwen3",
  "text": "Ice cream, delicious free ice cream here!"
}
```

Voi workflow Qwen3, backend chi patch `Speech Text`. `Voice Direction` giu nguyen gia tri mac dinh trong file JSON; muon doi giong thi sua text trong node `2. Voice Direction` cua workflow JSON.

## Workflow JSON Can Co Gi

Workflow phai la JSON API format cua ComfyUI, dang object node-id -> node-data:

```json
{
  "46": {
    "inputs": {
      "value": "old prompt"
    },
    "class_type": "PrimitiveStringMultiline",
    "_meta": {
      "title": "$prompt.value!"
    }
  }
}
```

Backend nhin vao `_meta.title`.

```text
$prompt.value!
 |      |    |
 |      |    bat buoc co trong request/config
 |      field trong node["inputs"]
 param trong request/config
```

Tag hay dung:

```text
$prompt.value!
$text.value!
$width.value
$height.value
$fps.value
$duration.value
$length.value
$seed.value
$input_image.image
$input_audio.audio
$filename_prefix.filename_prefix
```

Doc file chi tiet: [docs/COMFYUI_WORKFLOW_JSON.md](docs/COMFYUI_WORKFLOW_JSON.md).

## Output Workflow

Workflow can co node save output de ComfyUI history tra file ve backend:

- Anh: `SaveImage` hoac node tra `images`.
- Video: `SaveVideo`, `VHS_VideoCombine`, hoac node tra `videos`, `gifs`, `files`.
- Audio: `SaveAudioMP3`, `SaveAudio`, hoac node tra `audios`, `files`.

Backend se doc ComfyUI history va tu nhan dien:

```text
.png .jpg .jpeg .webp -> image
.mp4 .webm .mov .gif  -> video
.mp3 .wav .flac .ogg  -> audio
```

## Test

```powershell
cd backend_comfyui_v2
.\.venv\Scripts\python.exe -m pytest -q
```

Da test logic/unit/API mock:

```text
11 passed
```

Can test them voi ComfyUI that de xac nhan workflow local, model, custom nodes va output file deu dung.
