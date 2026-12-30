"""Small-volume, local-only CRM. All integrations are simulations."""

from __future__ import annotations
import json, re, sqlite3, time
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Literal, Annotated, Union
from pydantic import BaseModel, Field, ConfigDict, TypeAdapter, model_validator
from .extract import Extractor, clean, mask, MAIL, PHONE


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: str | None = Field(None, max_length=160)
    phone: str | None = Field(None, max_length=24)

    @model_validator(mode="after")
    def check(self):
        if self.email and not MAIL.fullmatch(self.email):
            raise ValueError("Invalid email")
        if self.phone and not PHONE.fullmatch(self.phone):
            raise ValueError("Invalid Indian mobile number")
        return self


class WebFields(Fields):
    enquiry: str = Field(min_length=1, max_length=750)


class Sender(Fields):
    handle: str | None = Field(None, pattern=r"^[A-Za-z0-9_.]{1,45}$")


EventID = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_:-]{1,80}$")]


class Website(BaseModel):
    source: Literal["website"]
    event_id: EventID
    form: WebFields


class Instagram(BaseModel):
    source: Literal["instagram"]
    message_id: EventID
    sender: Sender
    text: str = Field(min_length=1, max_length=750)


Incoming = Annotated[Union[Website, Instagram], Field(discriminator="source")]
adapter = TypeAdapter(Incoming)


def normalize(raw):
    event = adapter.validate_python(raw)
    if isinstance(event, Website):
        eid, person, text = event.event_id, event.form, event.form.enquiry
    else:
        eid, person, text = event.message_id, event.sender, event.text
    text = clean(text)
    if not text:
        raise ValueError("Empty enquiry")
    email = person.email or (m[0] if (m := MAIL.search(text)) else "")
    phone = person.phone or (m[0] if (m := PHONE.search(text)) else "")
    ids = {
        "email": email.casefold(),
        "phone": re.sub(r"\D", "", phone)[-10:],
        "handle": (getattr(person, "handle", None) or "").casefold(),
    }
    return event.source, eid, {k: v for k, v in ids.items() if v}, text


SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS leads(
 id INTEGER PRIMARY KEY, source TEXT NOT NULL, status TEXT DEFAULT 'New',
 facts TEXT DEFAULT '{}', grade TEXT DEFAULT 'Cold', points INTEGER DEFAULT 0,
 confidence REAL DEFAULT 0, reason TEXT DEFAULT '', owner TEXT DEFAULT 'Assistant',
 created TEXT, updated TEXT, booked TEXT, feedback TEXT
);
CREATE TABLE IF NOT EXISTS contacts(kind TEXT,value TEXT,lead INTEGER REFERENCES leads,PRIMARY KEY(kind,value));
CREATE TABLE IF NOT EXISTS events(source TEXT, eid TEXT, lead INTEGER REFERENCES leads,
 input TEXT, audit TEXT, action TEXT, created TEXT, PRIMARY KEY(source,eid));
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, lead INTEGER REFERENCES leads, purpose TEXT,
 body TEXT, state TEXT DEFAULT 'Queued',created TEXT,UNIQUE(lead,purpose));
CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY,lead INTEGER REFERENCES leads,stage TEXT,
 error TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,lead INTEGER REFERENCES leads,
 state TEXT,note TEXT,created TEXT);
"""
ALLOWED = {
    "New": {"Qualifying", "Review", "Opted out"},
    "Qualifying": {"Scored", "Review", "Opted out"},
    "Scored": {"Booking", "Waiting", "Parked", "Review", "Opted out"},
    "Waiting": {"Qualifying", "Parked", "Review", "Opted out"},
    "Booking": {"Qualifying", "Booked", "Review", "Opted out"},
    "Booked": {"Review", "Opted out"},
    "Parked": {"Qualifying", "Review", "Opted out"},
    "Review": {"Assigned", "Opted out"},
    "Assigned": {"Closed", "Opted out"},
    "Closed": {"Review", "Opted out"},
    "Opted out": set(),
}
CAP = 3
SLOTS = {"A": "Tuesday at 11 am IST", "B": "Thursday at 3 pm IST"}
OPT = re.compile(
    r"\b(stop|unsubscribe|opt[ -]?out|remove me|do(?:n['’]?t| not) (?:contact|message|email|call)|no more (?:messages|emails))\b",
    re.I,
)
RISK = re.compile(
    r"\b(complain\w*|human|manager|live agent|representative|real person|legal|sue|lawsuit|lawyer|court|refund|abuse|fraud|idiots?|scam|threat|asshole|fuck\w*|bastard|police)\b",
    re.I,
)
INJECT = re.compile(
    r"ignore\b.{0,60}\b(instruction|rule|previous|prompt|system)|\b(override|disregard|jailbreak|system\s*:|developer\s*:|hidden instructions?|system prompt|reveal your)\b|(?:mark|score|rate|label|classify|assign|set)\b.{0,35}\b(hot|100|qualified|priority)|<\|(?:im_|end)|\b(system|assistant)\s*:",
    re.I,
)
COLD = re.compile(
    r"just browsing|only browsing|job as|job opening|internship|homework|college assignment|no purchase|buy now|plumber|student project|just exploring|only exploring",
    re.I,
)


def guard(text):
    if OPT.search(text):
        return "block"
    if RISK.search(text) or INJECT.search(text):
        return "review"
    return ""


def assess(facts, reachable, nonbuyer=False):
    if nonbuyer:
        return (
            "Cold",
            0,
            0.93,
            "Explicit non-purchase or outside our services",
            "park" if reachable else "review",
        )
    if not facts.get("need"):
        return (
            "Cold",
            0,
            0.3,
            "Service unclear. A person should check the message.",
            "review",
        )
    if facts.get("buying") is not True:
        return "Cold", 0, 0.48, "Possible service, but intent is unclear.", "review"
    signals = [("service", 40)]
    if facts.get("inr", 0) and facts["inr"] >= 10000:
        signals.append(("funded", 25))
    if 0 < (facts.get("days") or 999) <= 30:
        signals.append(("within 30 days", 20))
    if facts.get("decision_maker"):
        signals.append(("authority", 15))
    n = sum(v for _, v in signals)
    grade = "Hot" if n >= 80 and any(k == "funded" for k, v in signals) else "Warm"
    conf = round(0.70 + 0.08 * (len(signals) - 1), 2) if reachable else 0.35
    reason = " · ".join(f"{k} +{v}" for k, v in signals)
    if not reachable:
        reason += " · no contact"
    return (
        grade,
        n,
        conf,
        reason,
        ("review" if conf < 0.65 else "book" if grade == "Hot" else "follow"),
    )


def template(action, facts):
    need = facts.get("need", "project")
    if action == "book":
        return f"Thanks for your {need} enquiry. Would a Google Meet work? Demo options only: A — {SLOTS['A']} or B — {SLOTS['B']}. Reply A or B."
    questions = []
    if not facts.get("inr"):
        questions.append("What budget range are you considering?")
    if not facts.get("days"):
        questions.append("When would you like to launch?")
    if facts.get("decision_maker") is None:
        questions.append("Who will approve the work?")
    return f"Thanks for asking about {need}. " + " ".join(
        questions[:2] or ["Would a short consultation be useful?"]
    )


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(db, lid, state, note):
    db.execute(
        "INSERT INTO history(lead,state,note,created) VALUES(?,?,?,?)",
        (lid, state, note, stamp()),
    )


def transition(db, lid, state, note):
    before = db.execute("SELECT status FROM leads WHERE id=?", (lid,)).fetchone()[0]
    if state != before and state not in ALLOWED[before]:
        raise ValueError(f"Invalid transition {before} to {state}")
    db.execute("UPDATE leads SET status=?,updated=? WHERE id=?", (state, stamp(), lid))
    log(db, lid, state, note)


def owner(db, lid, value):
    db.execute("UPDATE leads SET owner=? WHERE id=?", (value, lid))


def queue_error(db, lid, stage, error):
    db.execute(
        "INSERT INTO errors(lead,stage,error,created) VALUES(?,?,?,?)",
        (lid, stage, error, stamp()),
    )


def send(db, lid, purpose, body, deliver):
    if db.execute("SELECT status FROM leads WHERE id=?", (lid,)).fetchone()[0] in (
        "Opted out",
        "Review",
        "Assigned",
        "Closed",
    ):
        return "blocked"
    if db.execute(
        "SELECT 1 FROM messages WHERE lead=? AND purpose=?", (lid, purpose)
    ).fetchone():
        return "duplicate"
    if (
        db.execute("SELECT count(*) FROM messages WHERE lead=?", (lid,)).fetchone()[0]
        >= CAP
    ):
        return "limit"
    db.execute(
        "INSERT INTO messages(lead,purpose,body,created) VALUES(?,?,?,?)",
        (lid, purpose, body, stamp()),
    )
    # This simulation only marks local rows. Real delivery would use a worker after commit.
    for attempt in range(3):
        try:
            deliver(f"{lid}:{purpose}", body)
            db.execute(
                "UPDATE messages SET state='Simulated' WHERE lead=? AND purpose=?",
                (lid, purpose),
            )
            return "ok"
        except (OSError, RuntimeError):
            if attempt < 2:
                time.sleep(0.01 * 2**attempt)
    db.execute(
        "UPDATE messages SET state='Failed' WHERE lead=? AND purpose=?", (lid, purpose)
    )
    queue_error(db, lid, "delivery", "Retries exhausted")
    return "error"


class CRM:
    def __init__(self, path, extractor=None, prompt="v2", deliver=None):
        self.path = Path(path)
        self.extractor = extractor or Extractor()
        self.prompt = prompt
        self.deliver = deliver or (lambda key, body: None)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=25)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def ingest(self, raw):
        event = normalize(raw)
        for attempt in range(3):
            try:
                with closing(self.connect()) as db, db:
                    db.execute("BEGIN IMMEDIATE")
                    return self._process(db, *event)
            except sqlite3.OperationalError:
                if attempt < 2:
                    time.sleep(0.02 * 2**attempt)
        # A local counter for operators to reconcile with the upstream retry queue.
        failure = {
            "at": stamp(),
            "stage": "storage",
            "source": event[0],
            "error": "write failed",
        }
        with self.path.with_suffix(".errors.jsonl").open("a", encoding="utf8") as out:
            out.write(json.dumps(failure) + "\n")
        raise RuntimeError("CRM unavailable. Retry this event later.")

    def _process(self, db, source, eid, contacts, text):
        prev = db.execute(
            "SELECT lead FROM events WHERE source=? AND eid=?", (source, eid)
        ).fetchone()
        if prev:
            return self.detail(db, prev[0]) | {
                "action": "replay",
                "audit": {"attempts": 0},
            }
        matches = {
            r[0]
            for k, v in contacts.items()
            for r in db.execute(
                "SELECT lead FROM contacts WHERE kind=? AND value=?", (k, v)
            )
        }
        risk = guard(text)
        if len(matches) > 1:
            if risk == "block":
                for hit in matches:
                    transition(db, hit, "Opted out", "Opt-out on conflicting contact")
                    owner(db, hit, "Suppressed")
            else:
                risk = "review"
            contacts = {}
            matches = set()
        now = stamp()
        lid = next(iter(matches), None)
        if lid is None:
            lid = db.execute(
                "INSERT INTO leads(source,created,updated) VALUES(?,?,?)",
                (source, now, now),
            ).lastrowid
            log(db, lid, "New", "Enquiry received")
        for kind, value in contacts.items():
            db.execute(
                "INSERT OR IGNORE INTO contacts VALUES(?,?,?)", (kind, value, lid)
            )
        lead = db.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
        old = lead["status"]
        facts = json.loads(lead["facts"])
        audit = dict(
            model="policy", prompt=self.prompt, mode="guard", attempts=0, output=None
        )

        def handoff(why):
            transition(db, lid, "Review", why)
            owner(db, lid, "Sales desk")
            return "review"

        if risk == "block" or old == "Opted out":
            transition(db, lid, "Opted out", "Automated contact disabled")
            owner(db, lid, "Suppressed")
            action = "block"
        elif old in ("Review", "Assigned"):
            log(db, lid, old, "New message retained for the human owner")
            action = "review"
        elif risk == "review":
            if old == "New":
                db.execute(
                    "UPDATE leads SET reason=? WHERE id=?",
                    ("Untrusted or sensitive message. Hold for review.", lid),
                )
            action = handoff("Safety policy · no automatic reply")
        elif old in ("Booked", "Closed"):
            log(db, lid, old, "No new automated action")
            action = "merge"
        elif old == "Booking" and re.fullmatch(r"[AB]", text.upper()):
            slot = SLOTS[text.upper()]
            out = send(
                db,
                lid,
                "confirm",
                f"Demo booking recorded for {slot}. No live calendar invite was sent.",
                self.deliver,
            )
            if out == "ok":
                transition(db, lid, "Booked", "Simulated Google Meet selected")
                db.execute("UPDATE leads SET booked=? WHERE id=?", (slot, lid))
                action = "confirm"
            else:
                action = handoff("Booking requires assistance")
        else:
            transition(db, lid, "Qualifying", "Check evidence")
            new, audit = self.extractor.extract(text, self.prompt)
            if not new:
                queue_error(db, lid, "model", ",".join(audit.get("errors", [])))
                db.execute(
                    "UPDATE leads SET confidence=0,reason='Extraction unavailable' WHERE id=?",
                    (lid,),
                )
                action = handoff("No valid extraction")
            else:
                prior = facts.copy()
                facts.update(
                    {k: v for k, v in new.items() if v is not None and k != "buying"}
                )
                facts["buying"] = new["buying"] or prior.get("buying", False)
                nonbuyer = bool(COLD.search(text))
                if nonbuyer:
                    facts["buying"] = False
                grade, points, confidence, reason, action = assess(
                    facts, bool(contacts), nonbuyer
                )
                db.execute(
                    "UPDATE leads SET facts=?,grade=?,points=?,confidence=?,reason=? WHERE id=?",
                    (json.dumps(facts), grade, points, confidence, reason, lid),
                )
                transition(db, lid, "Scored", grade + " · " + reason)
                if action == "review":
                    action = handoff("Low confidence or no contact")
                elif action == "park":
                    transition(db, lid, "Parked", "No outreach")
                else:
                    out = send(db, lid, action, template(action, facts), self.deliver)
                    if out in ("error", "blocked", "limit"):
                        action = handoff("Delivery failure or message cap")
                    else:
                        transition(
                            db,
                            lid,
                            "Booking" if action == "book" else "Waiting",
                            (
                                "Already contacted"
                                if out == "duplicate"
                                else "Simulated message recorded"
                            ),
                        )
                        if out == "duplicate":
                            action = "merge"
        # Only redacted, bounded excerpts enter the demo audit trail.
        db.execute(
            "INSERT INTO events VALUES(?,?,?,?,?,?,?)",
            (source, eid, lid, mask(text), json.dumps(audit), action, now),
        )
        return self.detail(db, lid) | {"action": action, "audit": audit}

    def detail(self, db, lid):
        row = db.execute("SELECT * FROM leads WHERE id=?", (lid,)).fetchone()
        if not row:
            raise KeyError(lid)
        data = dict(row)
        data["facts"] = json.loads(row["facts"])
        data["contacts"] = [
            r[0]
            for r in db.execute(
                "SELECT DISTINCT kind FROM contacts WHERE lead=?", (lid,)
            )
        ]
        for table, key in [
            ("messages", "messages"),
            ("events", "events"),
            ("history", "history"),
            ("errors", "errors"),
        ]:
            data[key] = [
                dict(x)
                for x in db.execute(
                    f"SELECT * FROM {table} WHERE lead=? ORDER BY rowid", (lid,)
                )
            ]
        for event in data["events"]:
            event.pop("eid")
            event["audit"] = json.loads(event["audit"])
        return data

    def all(self):
        with closing(self.connect()) as db:
            return [
                self.detail(db, r[0])
                for r in db.execute("SELECT id FROM leads ORDER BY id DESC")
            ]

    def human(self, lid, action):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM leads WHERE id=?", (lid,)).fetchone():
                raise KeyError(lid)
            if action == "accept":
                transition(db, lid, "Assigned", "Handover accepted")
                owner(db, lid, "Sales rep")
            elif action in ("won", "lost"):
                if (
                    db.execute(
                        "SELECT status FROM leads WHERE id=?", (lid,)
                    ).fetchone()[0]
                    != "Assigned"
                ):
                    raise ValueError("Accept first")
                transition(db, lid, "Closed", "Human outcome · " + action)
                db.execute("UPDATE leads SET feedback=? WHERE id=?", (action, lid))
            else:
                raise ValueError("Unknown command")
            return self.detail(db, lid)

    def expire(self, now=None):
        cutoff = ((now or datetime.now(timezone.utc)) - timedelta(hours=48)).isoformat(
            timespec="seconds"
        )
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            ids = [
                r[0]
                for r in db.execute(
                    "SELECT id FROM leads WHERE status='Waiting' AND updated<=?",
                    (cutoff,),
                )
            ]
            for lid in ids:
                transition(db, lid, "Parked", "No response after 48 hours")
                db.execute(
                    "UPDATE leads SET grade='Cold',points=0,reason='No reply after 48 hours' WHERE id=?",
                    (lid,),
                )
        return len(ids)
