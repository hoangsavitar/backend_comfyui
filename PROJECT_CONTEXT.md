# Project Context - ComfyUI Media Adapter Backend v2

Tai lieu nay dung de copy sang project/agent khac de tiep tuc lam viec ma khong can doc lai toan bo lich su trao doi.

## 1. Muc Tieu

Project `backend_comfyui_v2` la backend trung gian giua ung dung client va ComfyUI.

Muc tieu chinh:

- Giu API video cu tu `backend_comfyui` de Chatfire/app hien tai khong bi vo.
- Mo rong backend de chay duoc nhieu loai media: image, video, audio.
- Khong hard-code ComfyUI node ID nua.
- Patch workflow JSON bang tag trong `_meta.title`, vi du `$prompt.value!`.
- Quan ly task bang SQLite de restart server khong mat task da luu.
- Tra ve URL download file output qua backend.

Backend cu nam o:

```text
backend_comfyui/
```

Backend moi nam o:

```text
backend_comfyui_v2/
```

Backend cu khong bi sua pha.

## 2. Trang Thai Hien Tai

Da implement:

- FastAPI app v2.
- API Chatfire-compatible cho video.
- API media chung cho image/video/audio.
- Model registry doc tu `config.yaml`.
- Workflow manager patch workflow bang tag `$...`.
- ComfyUI client queue prompt, websocket progress, history polling, file view.
- Asset manager upload input image/audio.
- SQLite task store.
- Output extractor cho image/video/audio.
- Workflow video LTX da convert tag.
- Workflow audio Qwen3 VoiceDesign da them va test that voi ComfyUI.
- Flux2 image generation tu dong chon workflow theo 0-5 reference images.
- Docs va tests.

Da test unit/API mock:

```text
37 passed
```

Da test end-to-end voi ComfyUI that:

- Video `chatfire-video-1`: completed, tra `video/mp4`.
- Audio `audio-qwen3`: completed, tra `audio/mpeg`.
- Flux2 `image-flux2-reference` voi 0, 1 va 2 reference images: completed, tra image artifact va `image_url`.
- Flux2 3 reference images da queue va patch dung ba `LoadImage`, sau do duoc interrupt/cancelled theo yeu cau; 4r va 5r chua chay E2E.

Backend dang duoc test o:

```text
http://127.0.0.1:8000
```

## 3. Kien Truc

Thu muc chinh:

```text
backend_comfyui_v2/
  app/
    main.py
    api/
      chatfire_video.py
      media.py
      health.py
      helpers.py
    core/
      auth.py
      asset_manager.py
      comfy_client.py
      config.py
      media_executor.py
      model_registry.py
      output_extractor.py
      runtime.py
      task_store.py
      workflow_manager.py
    schemas/
      media.py
  workflows/
    selfhost/
      video_ltx.json
      image_flux.json
      image_flux2_reference_0r.json
      image_flux2_reference_1r.json
      image_flux2_reference_2r.json
      image_flux2_reference_3r.json
      image_flux2_reference_4r.json
      image_flux2_reference_5r.json
      audio_tts_edge.json
      audio_qwen3_voice_design.json
  docs/
    COMFYUI_WORKFLOW_JSON.md
  config.yaml
  config.example.yaml
  README.md
  PROJECT_CONTEXT.md
```

Luong xu ly:

```text
Client request
  -> FastAPI router
  -> auth check
  -> ModelRegistry resolve model
  -> MediaExecutor tao task SQLite
  -> AssetManager download/upload input asset neu co
  -> WorkflowManager load + patch workflow JSON bang tag $...
  -> ComfyClient queue prompt vao ComfyUI
  -> websocket/poll history
  -> OutputExtractor tim image/video/audio artifact
  -> TaskStore update completed/failed
  -> Client poll task va lay media URL
```

## 4. Config Model

File:

```text
backend_comfyui_v2/config.yaml
```

Model hien co:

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

  image-flux2-reference:
    media_type: image
    workflow_variants:
      0: workflows/selfhost/image_flux2_reference_0r.json
      1: workflows/selfhost/image_flux2_reference_1r.json
      2: workflows/selfhost/image_flux2_reference_2r.json
      3: workflows/selfhost/image_flux2_reference_3r.json
      4: workflows/selfhost/image_flux2_reference_4r.json
      5: workflows/selfhost/image_flux2_reference_5r.json
    defaults:
      width: 768
      height: 1376
      filename_prefix: image/flux2_reference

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

`model` trong request phai trung key trong `models`.

## 5. Workflow JSON Chinh

Video LTX:

```text
backend_comfyui_v2/workflows/selfhost/video_ltx.json
```

Dung cho model:

```text
chatfire-video-1
```

Tag hien co:

```text
$input_image.image
$filename_prefix.filename_prefix
$seed.value
$height.value
$length.value
$prompt.value!
$width.value
$fps.value
```

Audio Qwen3 VoiceDesign:

```text
backend_comfyui_v2/workflows/selfhost/audio_qwen3_voice_design.json
```

Dung cho model:

```text
audio-qwen3
```

Tag hien co:

```text
$text.positive!
$filename_prefix.filename_prefix
```

Luu y workflow Qwen3:

- Node `1. Speech Text` dung `inputs.positive`, nen tag phai la `$text.positive!`.
- Node `2. Voice Direction` dang giu nguyen text mac dinh trong JSON.
- Neu muon doi giong doc thi sua text trong node `2. Voice Direction`.
- Neu sau nay muon client truyen voice direction qua API, doi title node do thanh `$voice_direction.positive` va gui trong `extra`.

Flux2 reference:

```text
backend_comfyui_v2/workflows/selfhost/image_flux2_reference_0r.json
...
backend_comfyui_v2/workflows/selfhost/image_flux2_reference_5r.json
```

Model `image-flux2-reference` dem `reference_images` va chon bien the cung so. Cac workflow dung tag `$input_image_1.image!` den `$input_image_5.image!`; kich thuoc dung multi-tag `$width.width|$height.height` tren ca latent va scheduler.

Output Flux2 dung generic media API:

```text
GET /v1/media/task/{task_id}
GET /v1/media/file/{task_id}/{artifact_id}
```

Task completed tra `artifacts` va shortcut `image_url`, tuong tu audio tra `audio_url`. File endpoint proxy ComfyUI `/view` va tra MIME type cua artifact.

## 6. API

Base URL local:

```text
http://127.0.0.1:8000
```

Health:

```http
GET /health
```

List models:

```http
GET /v1/models
```

### 6.1 Video API Chatfire-compatible

Submit:

```http
POST /v1/video/generations
```

Aliases:

```text
POST /video/generations
POST /v1/videos/generations
POST /v1/videos
```

Request:

```json
{
  "model": "chatfire-video-1",
  "prompt": "A cinematic scene",
  "image_url": "https://example.com/input.jpg",
  "duration": 6,
  "size": "16:9",
  "fps": 24,
  "width": 768,
  "height": 1360,
  "seed": 123
}
```

Compatibility note: voi API video Chatfire, neu `model` khong co trong `config.yaml`, backend fallback ve `chatfire-video-1` thay vi tra `model_not_found`. Ly do la app cu co the gui ten model tuy y.

Response:

```json
{
  "id": "task-id",
  "task_id": "task-id",
  "status": "queued"
}
```

Poll:

```http
GET /v1/video/task/{task_id}
```

Running:

```json
{
  "id": "task-id",
  "task_id": "task-id",
  "status": "running"
}
```

Completed:

```json
{
  "id": "task-id",
  "task_id": "task-id",
  "status": "completed",
  "video_url": "http://127.0.0.1:8000/v1/video/file/task-id"
}
```

Download:

```http
GET /v1/video/file/{task_id}
```

### 6.2 Generic Media API

Submit:

```http
POST /v1/media/generations
```

Image request:

```json
{
  "model": "image-flux",
  "prompt": "A cyberpunk city",
  "width": 1024,
  "height": 1024
}
```

Audio Qwen3 request:

```json
{
  "model": "audio-qwen3",
  "text": "This is a text to speech test."
}
```

Response:

```json
{
  "id": "task-id",
  "task_id": "task-id",
  "status": "queued"
}
```

Poll:

```http
GET /v1/media/task/{task_id}
```

Completed audio example:

```json
{
  "id": "task-id",
  "status": "completed",
  "model": "audio-qwen3",
  "media_type": "audio",
  "prompt_id": "comfy-prompt-id",
  "progress": 1.0,
  "artifacts": [
    {
      "id": "artifact_0",
      "type": "audio",
      "filename": "qwen3_voice_00002_.mp3",
      "subfolder": "audio",
      "type_in_comfy": "output",
      "mime_type": "audio/mpeg",
      "url": "http://127.0.0.1:8000/v1/media/file/task-id/artifact_0"
    }
  ],
  "audio_url": "http://127.0.0.1:8000/v1/media/file/task-id/artifact_0"
}
```

Download artifact:

```http
GET /v1/media/file/{task_id}/{artifact_id}
```

## 7. Request Schema Chinh

Generic request model:

```json
{
  "model": "string",
  "prompt": "string | null",
  "text": "string | null",
  "image": "base64/data-uri | null",
  "image_url": "url | null",
  "reference_images": ["url | data-uri | base64", "... toi da 5 anh"],
  "audio": "base64/data-uri | null",
  "audio_url": "url | null",
  "video": "base64/data-uri | null",
  "video_url": "url | null",
  "duration": "number | null",
  "duration_seconds": "number | null",
  "size": "16:9 | 1:1 | null",
  "fps": "integer | null",
  "width": "integer | null",
  "height": "integer | null",
  "seed": "integer | null",
  "voice": "string | null",
  "speed": "number | null",
  "filename_prefix": "string | null",
  "extra": {}
}
```

`extra` dung de truyen param moi khong co field rieng. Vi du neu workflow co `$voice_direction.positive`:

```json
{
  "model": "audio-qwen3",
  "text": "Hello",
  "extra": {
    "voice_direction": "Warm female voice, calm and natural."
  }
}
```

## 8. Workflow Tag Convention

Backend scan `_meta.title` cua moi node. Neu title bat dau bang `$`, backend parse theo format:

```text
$param.input!
```

Y nghia:

```text
param -> key trong request/config
input -> key trong node["inputs"]
!     -> required
```

Vi du:

```json
{
  "5": {
    "inputs": {
      "positive": "old text"
    },
    "_meta": {
      "title": "$text.positive!"
    }
  }
}
```

Backend se lay `request.text` va ghi vao:

```text
node["inputs"]["positive"]
```

Mot node co the patch nhieu field bang multi-tag, vi du `$width.width|$height.height`. Tag don cu van tuong thich.

Neu tag co `!` ma khong co gia tri, task fail voi:

```text
missing_required_workflow_param:{param}
```

## 9. Output Detection

Backend doc ComfyUI history va detect:

```text
images -> image
videos -> video
gifs   -> video
audios -> audio
audio  -> audio
files  -> doan theo extension
```

Extension support:

```text
.png .jpg .jpeg .webp -> image
.mp4 .webm .mov .gif  -> video
.mp3 .wav .flac .ogg  -> audio
```

Qwen3 VoiceDesign tra output:

```json
{
  "outputs": {
    "8": {
      "audio": [
        {
          "filename": "qwen3_voice_00002_.mp3",
          "subfolder": "audio",
          "type": "output"
        }
      ]
    }
  }
}
```

Viec support key `audio` so it da duoc them vao `output_extractor.py`.

## 10. Quyet Dinh Ky Thuat

- Tao thu muc moi `backend_comfyui_v2/`, khong refactor truc tiep backend cu.
- Khong dung ComfyUI node ID trong code.
- Dung `_meta.title` tag `$...` de patch workflow.
- Dung `config.yaml` de map model -> workflow.
- API video Chatfire fallback unknown model ve `chatfire-video-1` de giu tuong thich voi client cu.
- Dung SQLite cho task store.
- Dung FastAPI + httpx + websockets.
- Chua dung RunningHub, chi selfhost ComfyUI.
- Khong copy nguyen Pixelle-Video; chi hoc pattern workflow registry/media executor.
- Workflow loader doc `utf-8-sig` de chiu duoc file JSON co UTF-8 BOM.
- Output extractor support ca `audio` va `audios`.

## 11. Test Da Chay

Unit/API mock:

```powershell
cd backend_comfyui
.\.venv\Scripts\python.exe -m pytest -q ..\backend_comfyui_v2
```

Ket qua gan nhat:

```text
37 passed
```

End-to-end voi ComfyUI that:

Video:

```text
POST /v1/video/generations
model=chatfire-video-1
status=completed
download content-type=video/mp4
```

Audio Qwen3:

```text
POST /v1/media/generations
model=audio-qwen3
status=completed
download content-type=audio/mpeg
```

## 12. Viec Dang Lam / Viec Tiep Theo

Viec nen lam tiep:

- Them endpoint cancel task neu can.
- Them cleanup task cu trong SQLite neu database lon.
- Them endpoint xem ComfyUI prompt_id/history debug.
- Them support `video_url` input neu can video-to-video hoac analyse video.
- Them API OpenAI-compatible rieng cho image/audio neu app ben kia yeu cau format OpenAI chuan.
- Them test end-to-end script rieng, vi hien tai E2E dang chay thu cong bang Python script.
- Sua `public_base_url` trong `config.yaml` neu deploy khac `http://127.0.0.1:8000`.

Can can than:

- Neu start backend tren port khac 8000 ma `public_base_url` van la 8000, URL tra ve van tro ve 8000.
- Neu workflow moi dung input field khac `value`, tag phai dung field do. Vi du `easy positive` dung `$text.positive!`.
- Neu ComfyUI output key la custom format moi, can them vao `output_extractor.py`.

## 13. File Tai Lieu Lien Quan

Doc tong quan:

```text
backend_comfyui_v2/README.md
```

Doc workflow JSON:

```text
backend_comfyui_v2/docs/COMFYUI_WORKFLOW_JSON.md
```

Project context:

```text
backend_comfyui_v2/PROJECT_CONTEXT.md
```
