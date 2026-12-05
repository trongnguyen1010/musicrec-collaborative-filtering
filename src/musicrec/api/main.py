"""FastAPI entry point serving a verified demo release (see scripts/export_release.py).

Environment: MUSICREC_RELEASE_DIR (release directory), MUSICREC_TEST_TARGETS (official test
artists per user, scripts/export_test_targets.py; optional, only shown after recommending)
and MUSICREC_CORS_ORIGINS (comma-separated origins allowed to call the API from a browser,
e.g. the Vercel domain).
Local frontends on localhost or 127.0.0.1 are allowed on any port.
"""

import json
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from musicrec.api.schemas import (
    ArtistResponse,
    HealthResponse,
    HistoryItemResponse,
    RecommendationResponse,
    RecommendRequest,
    RecommendResponse,
    TestTargetsResponse,
    UserHistoryResponse,
    UserSummary,
)
from musicrec.serving.release import load_release
from musicrec.serving.service import (
    ArtistInfo,
    DemoService,
    ProfileEntry,
    RecommendationResult,
    UnknownUserError,
)

DEFAULT_RELEASE_DIR = "artifacts/releases/demo-chinh-thuc-20261026"
DEFAULT_TEST_TARGETS = "artifacts/evaluation/test_targets_chinh_thuc_20261026.json"
LOCAL_ORIGIN_REGEX = r"http://(localhost|127\.0\.0\.1)(:\d+)?"


def _load_from_environment() -> DemoService:
    return DemoService(load_release(Path(os.getenv("MUSICREC_RELEASE_DIR", DEFAULT_RELEASE_DIR))))


def _targets_from_environment() -> dict[str, list[str]] | None:
    """Official test artists per user, or None when the file is absent (feature hidden)."""
    path = Path(os.getenv("MUSICREC_TEST_TARGETS", DEFAULT_TEST_TARGETS))
    if not path.is_file():
        return None
    users: dict[str, list[str]] = json.loads(path.read_text(encoding="utf-8"))["users"]
    return users


def _artist(info: ArtistInfo) -> dict[str, Any]:
    return asdict(info)


def create_app(
    load_service: Callable[[], DemoService] = _load_from_environment,
    load_targets: Callable[[], dict[str, list[str]] | None] = _targets_from_environment,
) -> FastAPI:
    """Build the app; the service is loaded once at startup, never per request."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.service = load_service()
        app.state.targets = load_targets()
        yield

    app = FastAPI(title="MusicRec API", version="0.2.0", lifespan=lifespan)
    origins = os.getenv("MUSICREC_CORS_ORIGINS", "")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
        allow_origin_regex=LOCAL_ORIGIN_REGEX,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    def service(request: Request) -> DemoService:
        loaded: DemoService = request.app.state.service
        return loaded

    def respond(svc: DemoService, result: RecommendationResult) -> RecommendResponse:
        return RecommendResponse(
            model_version=result.release,
            branch=result.branch,
            model=result.model,
            fallback_used=result.fallback_used,
            fallback_reason=result.fallback_reason,
            ignored_item_ids=result.ignored_item_ids,
            mean_listeners=svc.mean_listeners(result.recommendations),
            recommendations=[
                RecommendationResponse(
                    rank=rank,
                    score=item.score,
                    reason=item.reason,
                    **_artist(svc.artist(item.item_id)),
                )
                for rank, item in enumerate(result.recommendations, 1)
            ],
        )

    @app.get("/health", response_model=HealthResponse)
    def health(request: Request) -> HealthResponse:
        """Release version and the pinned model configurations it serves."""
        svc = service(request)
        return HealthResponse(
            status="ok",
            model_version=svc.release.version,
            models=svc.release.manifest["provenance"]["models"],
        )

    @app.get("/artists", response_model=list[ArtistResponse])
    def artists(
        request: Request, q: str = "", limit: int = Query(default=20, ge=1, le=100)
    ) -> list[ArtistResponse]:
        """Search artists a new user can pick (the M2 catalog), most listened first."""
        return [ArtistResponse(**_artist(a)) for a in service(request).search_artists(q, limit)]

    @app.get("/users", response_model=list[UserSummary])
    def users(
        request: Request,
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=50, ge=1, le=2000),
    ) -> list[UserSummary]:
        """Existing train users with the size of their masked history."""
        svc = service(request)
        return [
            UserSummary(user_id=user, history_size=len(svc.masked_items(user)))
            for user in svc.users[offset : offset + limit]
        ]

    @app.get("/users/{user_id}/history", response_model=UserHistoryResponse)
    def history(
        request: Request, user_id: str, limit: int = Query(default=20, ge=1, le=500)
    ) -> UserHistoryResponse:
        """Train and validation artists of a user, the items the demo never recommends."""
        svc = service(request)
        frames: list[tuple[Literal["train", "validation"], str, float]] = []
        splits: list[tuple[Literal["train", "validation"], pd.DataFrame]] = [
            ("train", svc.release.train),
            ("validation", svc.release.validation),
        ]
        for split, frame in splits:
            rows = frame[frame.user_id == user_id]
            frames.extend(
                (split, str(item), float(count))
                for item, count in zip(rows.item_id, rows.listening_count, strict=True)
            )
        if not frames:
            raise HTTPException(status_code=404, detail=f"Unknown user_id: {user_id}")
        frames.sort(key=lambda row: (-row[2], row[1]))
        return UserHistoryResponse(
            user_id=user_id,
            total=len(frames),
            items=[
                HistoryItemResponse(listening_count=count, split=split, **_artist(svc.artist(item)))
                for split, item, count in frames[:limit]
            ],
        )

    @app.get("/users/{user_id}/test-targets", response_model=TestTargetsResponse)
    def test_targets(request: Request, user_id: str) -> TestTargetsResponse:
        """Official test artists of a user, to check a list after it was produced.

        The models never read these; train and validation stay the only input. Targets
        outside the train catalog are left out, as in the official evaluation.
        """
        svc = service(request)
        targets: dict[str, list[str]] | None = request.app.state.targets
        if targets is None:
            raise HTTPException(status_code=503, detail="Test targets are not loaded")
        if user_id not in svc.users_set:
            raise HTTPException(status_code=404, detail=f"Unknown user_id: {user_id}")
        items = sorted(
            (svc.artist(item) for item in targets.get(user_id, [])),
            key=lambda a: (-a.listeners, a.name.casefold(), a.item_id),
        )
        return TestTargetsResponse(
            user_id=user_id, items=[ArtistResponse(**_artist(a)) for a in items]
        )

    @app.post("/recommend", response_model=RecommendResponse)
    def recommend(request: Request, body: RecommendRequest) -> RecommendResponse:
        """Existing user -> chosen model; new user -> M2; empty profile -> Popularity."""
        svc = service(request)
        try:
            if body.user_id:
                params = (
                    None
                    if body.m1_lambda is None or body.m1_beta is None
                    else (body.m1_lambda, body.m1_beta)
                )
                result = svc.recommend_existing(body.user_id, body.k, body.model, params)
            else:
                profile = [
                    ProfileEntry(entry.item_id, entry.listening_count)
                    for entry in body.history or []
                ]
                result = svc.recommend_new(profile, body.k)
        except UnknownUserError as error:
            raise HTTPException(status_code=404, detail=f"Unknown user_id: {error}") from error
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return respond(svc, result)

    return app


app = create_app()
