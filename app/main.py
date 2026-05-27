from __future__ import annotations

import logging

from fastapi import FastAPI

from app.api import chatfire_video, health, media


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("comfyui_v2.api")

app = FastAPI(title="ComfyUI Media Adapter Backend", version="2.0.0")


@app.middleware("http")
async def log_requests(request, call_next):
    logger.info("Incoming Request: %s %s", request.method, request.url.path)
    return await call_next(request)


app.include_router(health.router)
app.include_router(chatfire_video.router)
app.include_router(media.router)
