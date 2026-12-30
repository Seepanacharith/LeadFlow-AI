"""Run locally with python -m uvicorn app.main:app."""

import json
from contextlib import closing
from uuid import uuid4
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .workflow import CRM, Incoming, Extractor
from .extract import ROOT


def create_app(store=None):
    @asynccontextmanager
    async def lifespan(app):
        path = os.getenv("LEADFLOW_MODEL")
        prompt = os.getenv("LEADFLOW_PROMPT", "v2")
        if prompt not in ("v1", "v2"):
            raise ValueError("Expected v1 or v2")
        app.state.crm = store or CRM(
            os.getenv("LEADFLOW_DB", "leads.sqlite3"), Extractor(path), prompt
        )
        yield

    app = FastAPI(title="LeadFlow", version="1.0", lifespan=lifespan)
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if request.method != "GET" and request.headers.get("origin") not in (
            None,
            "http://" + request.headers.get("host"),
        ):
            return JSONResponse({"detail": "Local requests only"}, status_code=403)
        res = await call_next(request)
        res.headers["Cache-Control"] = "no-store"
        return res

    @app.get("/api/desk")
    def desk():
        crm = app.state.crm
        crm.expire()
        return {"mode": crm.extractor.mode, "prompt": crm.prompt, "leads": crm.all()}

    @app.get("/api/samples")
    def samples():
        return [
            {"id": c["id"], "event": c["event"]}
            for c in json.loads(
                (ROOT / "evaluation/cases.json").read_text(encoding="utf8")
            )
        ]

    @app.get("/api/evaluation")
    def results():
        p = ROOT / "evaluation/results.json"
        if not p.exists():
            raise HTTPException(404, "Run evaluation first")
        return json.loads(p.read_text())

    @app.post("/api/events")
    def intake(event: Incoming):
        try:
            return app.state.crm.ingest(event)
        except ValueError as exc:
            raise HTTPException(422, "Check the enquiry fields") from exc
        except RuntimeError as exc:
            raise HTTPException(503, "Retry the same event ID") from exc

    @app.post("/api/leads/{lid}/reply/{option}")
    def simulate(lid: int, option: str):
        crm = app.state.crm
        with closing(crm.connect()) as db:
            row = db.execute("SELECT status FROM leads WHERE id=?", (lid,)).fetchone()
            if not row or row[0] != "Booking" or option not in ("A", "B"):
                raise HTTPException(409, "No open booking")
            contacts = dict(
                db.execute("SELECT kind,value FROM contacts WHERE lead=?", (lid,))
            )
        return crm.ingest(
            {
                "source": "instagram",
                "message_id": "reply-" + str(uuid4()),
                "sender": contacts,
                "text": option,
            }
            if "handle" in contacts
            else {
                "source": "website",
                "event_id": "reply-" + str(uuid4()),
                "form": dict(contacts, enquiry=option),
            }
        )

    @app.post("/api/leads/{lid}/{command}")
    def operator(lid: int, command: str):
        try:
            return app.state.crm.human(lid, command)
        except KeyError:
            raise HTTPException(404, "Unknown lead")
        except ValueError:
            raise HTTPException(409, "Action unavailable in current state")

    app.mount(
        "/", StaticFiles(directory=ROOT / "app/static", html=True), name="console"
    )
    return app


app = create_app()
