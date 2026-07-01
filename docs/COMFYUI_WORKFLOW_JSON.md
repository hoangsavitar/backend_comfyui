# Huong Dan File JSON Workflow Cua ComfyUI

Tai lieu nay giai thich workflow JSON can co gi de backend v2 co the chay duoc. Day la phan quan trong nhat khi ban them workflow moi cho anh, video hoac audio.

## 1. Backend V2 Doc Workflow Nhu The Nao

Backend v2 khong sua workflow bang node ID co dinh. No lam theo 4 buoc:

```text
1. Doc file JSON workflow
2. Quet tat ca node co _meta.title bat dau bang $
3. Lay gia tri tu request/config
4. Ghi vao node["inputs"][field]
```

Vi du node trong workflow:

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

Request:

```json
{
  "model": "image-flux",
  "prompt": "a cat wearing armor"
}
```

Sau khi patch:

```json
{
  "46": {
    "inputs": {
      "value": "a cat wearing armor"
    },
    "class_type": "PrimitiveStringMultiline",
    "_meta": {
      "title": "$prompt.value!"
    }
  }
}
```

Node ID `46` khong quan trong. Ban co the doi workflow, ID thay doi van duoc, mien `_meta.title` dung.

## 2. Format Tag `$param.input!`

Cu phap:

```text
$param_name.input_name!
```

Y nghia:

```text
$prompt.value!
  prompt -> ten tham so trong request/config
  value  -> ten field trong node["inputs"]
  !      -> required, bat buoc co gia tri
```

Neu tag khong co `!`, backend chi patch khi request/config co gia tri. Neu khong co, no giu nguyen gia tri cu trong workflow.

Neu mot node co nhieu field can patch, noi cac tag bang dau `|`:

```text
$width.width|$height.height
```

Backend se patch ca `inputs.width` va `inputs.height` tren cung node. Cu phap tag don cu van hoat dong.

Vi du optional:

```text
$seed.value
```

Neu request khong gui `seed`, backend tu tao seed, nen tag van duoc patch.

## 3. Cac Tag Nen Dung

Dung chung:

```text
$prompt.value!
$negative_prompt.value
$width.value
$height.value
$seed.value
$filename_prefix.filename_prefix
```

Video:

```text
$input_image.image
$input_image_1.image
$input_image_2.image
$fps.value
$duration.value
$length.value
```

Audio/TTS:

```text
$text.value!
$voice.value
$speed.value
$input_audio.audio
```

Luu y: field sau dau cham phai dung voi `inputs` cua node. Neu node cua workflow dung `inputs.positive` thay vi `inputs.value`, tag dung se la:

```text
$text.positive!
```

Giai thich cac tag quan trong:

| Tag | Dung cho | Backend se ghi vao |
| --- | --- | --- |
| `$prompt.value!` | Image/video prompt | `inputs.value` |
| `$text.value!` | Audio/TTS text | `inputs.value` |
| `$text.positive!` | Audio/TTS text voi node easy positive | `inputs.positive` |
| `$width.value` | Chieu rong | `inputs.value` |
| `$height.value` | Chieu cao | `inputs.value` |
| `$fps.value` | Frame rate video | `inputs.value` |
| `$length.value` | So frame video | `inputs.value` |
| `$seed.value` | Seed | `inputs.value` |
| `$input_image.image` | LoadImage node | `inputs.image` |
| `$input_image_1.image!` | LoadImage reference thu nhat | `inputs.image` |
| `$input_image_2.image!` | LoadImage reference thu hai | `inputs.image` |
| `$input_audio.audio` | Audio input node | `inputs.audio` |
| `$filename_prefix.filename_prefix` | Save node | `inputs.filename_prefix` |

## 4. Required `!` Nen Dat O Dau

Nen dat `!` cho input bat buoc de workflow khong chay voi du lieu rong:

```text
$prompt.value!
$text.value!
```

Khong nen dat `!` cho input co default hop ly:

```text
$width.value
$height.value
$seed.value
$voice.value
$speed.value
```

Neu workflow co `$prompt.value!` ma request/config khong co `prompt`, backend se fail som voi loi:

```text
missing_required_workflow_param:prompt
```

## 5. Workflow Anh Can Gi

Workflow anh toi thieu can:

```text
1. Node prompt co title $prompt.value!
2. Node width/height neu muon backend dieu khien kich thuoc
3. Node save image de ComfyUI history tra output images
```

Vi du node prompt:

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

### Workflow Flux2 co 0-5 anh reference

Moi so luong anh co graph `ReferenceLatent` khac nhau, nen backend dung mot workflow rieng cho tung bien the 0r-5r. Client van chi goi model `image-flux2-reference`; backend dem `reference_images` va tu chon file.

Tag bat buoc trong moi workflow Flux2:

```text
$prompt.text!
$seed.noise_seed
$filename_prefix.filename_prefix
$width.width|$height.height
```

Moi node `LoadImage` dung tag theo dung thu tu:

```text
$input_image_1.image!
$input_image_2.image!
...
$input_image_5.image!
```

`reference_images[0]` patch vao `input_image_1`, `reference_images[1]` patch vao `input_image_2`, va tiep tuc nhu vay. Khong su dung node ID de chon input luc runtime.

Sau khi workflow hoan tat, `SaveImage` phai dua output vao ComfyUI history duoi key `images`. Backend chuyen moi output thanh artifact va cung cap:

```text
GET /v1/media/task/{task_id}
GET /v1/media/file/{task_id}/{artifact_id}
```

Task response co `artifacts`, dong thoi anh dau tien duoc gan vao field `image_url`. Client khong can goi truc tiep ComfyUI `/view`.

Vi du width/height:

```json
{
  "41": {
    "inputs": {
      "value": 1024
    },
    "class_type": "PrimitiveInt",
    "_meta": {
      "title": "$width.value"
    }
  },
  "42": {
    "inputs": {
      "value": 1024
    },
    "class_type": "PrimitiveInt",
    "_meta": {
      "title": "$height.value"
    }
  }
}
```

Output nen co node nhu `SaveImage`:

```json
{
  "36": {
    "inputs": {
      "filename_prefix": "ComfyUI",
      "images": ["37", 0]
    },
    "class_type": "SaveImage",
    "_meta": {
      "title": "Save Image"
    }
  }
}
```

## 6. Workflow Video Can Gi

Workflow video toi thieu can:

```text
1. Prompt: $prompt.value!
2. Width/height: $width.value, $height.value
3. FPS hoac frame rate: $fps.value
4. Length/so frame: $length.value
5. Neu image-to-video: LoadImage node co $input_image.image
6. Node save video tra output .mp4/.webm/.gif
```

Vi du LoadImage dung:

```json
{
  "269": {
    "inputs": {
      "image": "old.jpg"
    },
    "class_type": "LoadImage",
    "_meta": {
      "title": "$input_image.image"
    }
  }
}
```

Khi request co `image_url`, backend se:

```text
1. Tai anh tu URL
2. Upload anh vao ComfyUI
3. Lay ten file ComfyUI tra ve
4. Ghi ten file vao inputs.image cua node $input_image.image
```

Vi du SaveVideo:

```json
{
  "273": {
    "inputs": {
      "filename_prefix": "video/LTX_2.3_i2v",
      "format": "mp4",
      "video": ["267:242", 0]
    },
    "class_type": "SaveVideo",
    "_meta": {
      "title": "$filename_prefix.filename_prefix"
    }
  }
}
```

`$filename_prefix.filename_prefix` khong bat buoc, nhung nen co de backend dat prefix rieng cho tung job.

## 7. Workflow Audio/TTS Can Gi

Workflow audio/TTS toi thieu can:

```text
1. Text input: $text.value!
2. Voice neu workflow support: $voice.value
3. Speed neu workflow support: $speed.value
4. Node save audio tra .mp3/.wav/.flac/.ogg
```

Vi du:

```json
{
  "3": {
    "inputs": {
      "value": "old text"
    },
    "class_type": "PrimitiveStringMultiline",
    "_meta": {
      "title": "$text.value!"
    }
  },
  "7": {
    "inputs": {
      "value": "vi-VN-HoaiMyNeural"
    },
    "class_type": "PrimitiveStringMultiline",
    "_meta": {
      "title": "$voice.value"
    }
  },
  "8": {
    "inputs": {
      "value": 1.0
    },
    "class_type": "PrimitiveFloat",
    "_meta": {
      "title": "$speed.value"
    }
  }
}
```

Output nen co node save audio:

```json
{
  "4": {
    "inputs": {
      "filename_prefix": "audio/ComfyUI",
      "audio": ["1", 0]
    },
    "class_type": "SaveAudioMP3",
    "_meta": {
      "title": "Save Audio MP3"
    }
  }
}
```

### Vi du Qwen3 VoiceDesign

Workflow `audio_qwen3_voice_design.json` dung custom node `FB_Qwen3TTSVoiceDesign`. Trong file cua ban:

```text
Node 5: 1. Speech Text
  inputs.positive = text can doc

Node 6: 2. Voice Direction
  inputs.positive = mo ta giong doc

Node 8: SaveAudioMP3
  inputs.filename_prefix = prefix file output
```

Backend chi can patch speech text, nen node `1. Speech Text` duoc doi title thanh:

```json
{
  "5": {
    "inputs": {
      "positive": "old text"
    },
    "class_type": "easy positive",
    "_meta": {
      "title": "$text.positive!"
    }
  }
}
```

Node `2. Voice Direction` duoc giu nguyen title va text mac dinh:

```json
{
  "6": {
    "inputs": {
      "positive": "Male voice. Extremely deep..."
    },
    "class_type": "easy positive",
    "_meta": {
      "title": "2. Voice Direction"
    }
  }
}
```

Neu sau nay muon backend cho app doi voice direction qua request, doi title node 6 thanh:

```text
$voice_direction.positive
```

Roi goi API voi:

```json
{
  "model": "audio-qwen3",
  "text": "Hello world",
  "extra": {
    "voice_direction": "Warm female voice, calm and natural."
  }
}
```

Hien tai theo yeu cau, node `Voice Direction` khong bi patch; muon doi giong thi sua truc tiep text trong JSON.

## 8. Output Backend Nhan Dien Nhu The Nao

Backend doc ComfyUI history va tim cac key:

```text
images -> image
videos -> video
gifs   -> video
audios -> audio
files  -> doan theo duoi file
```

Neu output nam trong `files`, backend doan theo extension:

```text
.png .jpg .jpeg .webp -> image
.mp4 .webm .mov .gif  -> video
.mp3 .wav .flac .ogg  -> audio
```

Neu workflow chay xong nhung khong co output hop le, task se failed voi:

```text
no_output_artifacts
```

## 9. Cach Them Workflow Moi

Lam theo thu tu:

1. Export workflow tu ComfyUI o API JSON format.
2. Luu vao `workflows/selfhost/`, vi du `workflows/selfhost/video_new.json`.
3. Mo ComfyUI hoac sua JSON de dat `_meta.title` cho cac input node bang tag `$...`.
4. Dam bao co node save output.
5. Them model moi vao `config.yaml`.

Vi du:

```yaml
models:
  my-video-model:
    media_type: video
    workflow: workflows/selfhost/video_new.json
    defaults:
      fps: 24
      width: 768
      height: 1360
      duration: 6
```

Goi API:

```json
{
  "model": "my-video-model",
  "prompt": "a spaceship landing",
  "image_url": "https://example.com/start.png"
}
```

## 10. Checklist Truoc Khi Chay

Kiem tra file workflow:

```text
[ ] File JSON nam trong workflows/selfhost/
[ ] La ComfyUI API workflow JSON, khong phai UI workflow sai format
[ ] Co _meta.title cho node input can patch
[ ] Title dung cu phap $param.input hoac $param.input!
[ ] Node required co dau !
[ ] Field sau dau cham ton tai trong node["inputs"]
[ ] Image input dung $input_image.image neu la LoadImage
[ ] Audio input dung $input_audio.audio neu workflow can audio
[ ] Co node save output
[ ] Output co extension backend nhan dien duoc
[ ] Model da duoc them vao config.yaml
```

## 11. Loi Thuong Gap

`missing_required_workflow_param:prompt`

Workflow co `$prompt.value!` nhung request/config khong co `prompt`.

`tagged_node_has_no_inputs`

Node co title `$...` nhung node khong co object `inputs`.

`invalid_workflow_tag`

Title bat dau bang `$` nhung sai format. Dung format:

```text
$prompt.value!
```

Khong dung:

```text
$prompt
prompt.value
$prompt-value
```

`no_output_artifacts`

ComfyUI chay xong nhung history khong co `images`, `videos`, `gifs`, `audios`, hoac `files` co extension hop le.

`cannot_fetch_file_from_comfy`

Backend da thay output trong history nhung khong tai duoc file qua ComfyUI `/view`. Kiem tra `filename`, `subfolder`, `type`, va ComfyUI server.

## 12. Cac Workflow Mau Trong Repo

Repo da co san:

```text
workflows/selfhost/video_ltx.json
workflows/selfhost/image_flux.json
workflows/selfhost/audio_tts_edge.json
workflows/selfhost/audio_qwen3_voice_design.json
```

Cac tag hien co:

```text
video_ltx.json:
  $input_image.image
  $filename_prefix.filename_prefix
  $seed.value
  $height.value
  $length.value
  $prompt.value!
  $width.value
  $fps.value

image_flux.json:
  $width.value
  $height.value
  $prompt.value!

audio_tts_edge.json:
  $text.value!
  $voice.value
  $speed.value

audio_qwen3_voice_design.json:
  $text.positive!
  $filename_prefix.filename_prefix
```
