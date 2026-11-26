"""Standalone FastAPI application for the optional review web UI."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from deeptutor.review.api import router as review_router


def _build_cors_settings() -> dict[str, object]:
    configured = os.environ.get("CORS_ORIGINS")
    origins = (
        [item.strip() for item in configured.split(",") if item.strip()]
        if configured is not None
        else ["http://localhost:3782", "http://127.0.0.1:3782", "http://[::1]:3782"]
    )
    return {"allow_origins": origins, "allow_credentials": True}


app = FastAPI(title="DeepTutor Review", version="1.7.3")
app.include_router(review_router, prefix="/api/review")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_build_cors_settings()["allow_origins"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
