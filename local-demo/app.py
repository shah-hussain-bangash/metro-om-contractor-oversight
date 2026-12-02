"""Run the Metro workflow in a local browser using synthetic data."""
import argparse
import secrets
import sys
from datetime import datetime, timedelta, timezone
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "02-incident-workflow"))
from workflow import Actor, Incident


REPORTER = Actor("reporter", "station-a")
DISPATCHER = Actor("dispatcher", "metro-desk")
CONTRACTOR = Actor("contractor", "demo-maintenance")
SUPERVISOR = Actor("supervisor", "metro-supervisor")
CSS = Path(__file__).with_name("style.css").read_bytes()


class Demo:
    def __init__(self):
        self.now = datetime(2027, 1, 12, 5, 0, tzinfo=timezone.utc)
        self.incidents = {}
        self.last_scan_count = None
        self.token = secrets.token_urlsafe(24)
        self.report("Escalator stops during service")
        self.report("Escalator handrail inspection")
        self.act("assign", "INC-002")
        self.act("advance")

    def report(self, title):
        if len(title) > 120:
            raise ValueError("Use a title of 120 characters or fewer.")
        key = f"INC-{len(self.incidents) + 1:03}"
        self.incidents[key] = Incident(key, title.strip(), "ESC-01", REPORTER, self.now)

    def act(self, action, key="", *, notes="", revision=0):
        if action == "advance":
            self.now += timedelta(minutes=121)
            return
        if action == "scan":
            self.last_scan_count = sum(incident.scan_overdue(self.now) for incident in self.incidents.values())
            return
        incident = self.incidents.get(key)
        if incident is None:
            raise ValueError("Select an existing incident.")
        if action == "assign":
            incident.assign(DISPATCHER, CONTRACTOR.identifier, self.now)
        elif action == "acknowledge":
            incident.acknowledge(CONTRACTOR, self.now)
        elif action == "submit":
            incident.submit_repair(CONTRACTOR, notes, self.now)
        elif action in {"approve", "return"}:
            if action == "return" and not notes.strip():
                raise ValueError("Add a reason to return the repair.")
            incident.review(SUPERVISOR, revision, action == "approve", self.now, reason=notes)
        else:
            raise ValueError("Unknown workflow action.")


def form(demo, action, label, *, incident=None, notes_label=""):
    fields = [("token", demo.token), ("action", action)]
    if incident:
        fields.extend([("incident", incident.identifier), ("revision", str(incident.revision))])
    inputs = "".join(f'<input type="hidden" name="{key}" value="{escape(value)}">' for key, value in fields)
    if notes_label:
        inputs += f'<label>{escape(notes_label)}<input name="notes" maxlength="500" required></label>'
    return f'<form action="/" method="post">{inputs}<button>{escape(label)}</button></form>'


def card(demo, item):
    actions = {
        "Reported": [("assign", "Assign as dispatcher", "")],
        "Assigned": [("acknowledge", "Acknowledge as contractor", "")],
        "Acknowledged": [("submit", "Submit as contractor", "Repair notes")],
        "Supervisor review": [("approve", "Approve as supervisor", ""), ("return", "Return repair", "Return reason")],
        "Closed": [],
    }
    buttons = "".join(form(demo, action, label, incident=item, notes_label=notes)
                      for action, label, notes in actions[item.status])
    timeline = "".join(f"<li>{event.at:%H:%M} UTC · {escape(event.action)} · {escape(event.actor)}</li>"
                       for event in item.events)
    history = ""
    decisions = {decision.revision: decision for decision in item.review_history}
    for evidence in item.repair_history:
        decision = decisions.get(evidence.revision)
        outcome = "Awaiting review" if decision is None else ("Approved" if decision.approved else "Returned")
        reason = f" — {escape(decision.reason)}" if decision and decision.reason else ""
        history += f"<p><strong>Revision {evidence.revision} · {outcome}</strong>{reason}<br>{escape(evidence.notes)}</p>"
    deadline = f"<p>Response due {item.deadline:%d %b %H:%M} UTC</p>" if item.deadline else ""
    return f"""<article>
      <p class="meta">{escape(item.identifier)} · {escape(item.asset)} · {escape(item.status)}</p>
      <h2>{escape(item.title)}</h2>{deadline}
      <div class="actions">{buttons}</div>{history}
      <details><summary>Audit trail</summary><ol>{timeline}</ol></details>
    </article>"""


def render(demo, error=""):
    rows = "".join(card(demo, item) for item in demo.incidents.values())
    opened = sum(item.status != "Closed" for item in demo.incidents.values())
    escalated = sum(item.escalated_at is not None for item in demo.incidents.values())
    notice = f'<p role="alert">{escape(error)}</p>' if error else ""
    scan_result = ""
    if demo.last_scan_count is not None:
        count = demo.last_scan_count
        message = {0: "No new escalations.", 1: "1 incident escalated."}.get(count, f"{count} incidents escalated.")
        scan_result = f'<p class="scan-result" role="status">Last overdue scan · {message}</p>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Metro O&amp;M | Station A</title><link rel="stylesheet" href="/style.css"></head>
<body><main><header><p class="meta">LOCAL WORKFLOW DEMO · STATION A</p>
<h1>Metro O&amp;M Oversight</h1>
<p>Simulated clock {demo.now:%d %b %Y %H:%M} UTC</p>
<div class="actions">{form(demo, "advance", "Advance 2h 1m")}{form(demo, "scan", "Scan overdue")}</div></header>
<section class="metrics" aria-label="Incident counts"><p><strong>{opened}</strong> Open incidents</p>
<p><strong>{escalated}</strong> Escalated</p><p><strong>{len(demo.incidents) - opened}</strong> Closed</p></section>
{scan_result}{notice}<section class="intake"><h2>Report an incident</h2>
<form action="/" method="post"><input type="hidden" name="token" value="{escape(demo.token)}">
<input type="hidden" name="action" value="report"><label>Fault on ESC-01
<input name="title" maxlength="120" required></label><button>Report fault</button></form></section>
<section class="queue" aria-label="Incident queue">{rows}</section>
<footer>Synthetic data · Session resets on restart</footer></main></body></html>"""


def handler_for(demo):
    class Handler(BaseHTTPRequestHandler):
        def send_body(self, status, content, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.path == "/":
                self.send_body(200, render(demo).encode(), "text/html; charset=utf-8")
            elif self.path == "/style.css":
                self.send_body(200, CSS, "text/css; charset=utf-8")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 8192:
                    raise ValueError("Invalid form size.")
                values = parse_qs(self.rfile.read(size).decode(), max_num_fields=8)
                get = lambda field: values.get(field, [""])[0]
                if get("token") != demo.token:
                    self.send_error(403)
                    return
                action = get("action")
                if action == "report":
                    demo.report(get("title"))
                else:
                    notes = get("notes")
                    if len(notes) > 500:
                        raise ValueError("Use 500 characters or fewer.")
                    demo.act(action, get("incident"), notes=notes, revision=int(get("revision") or "0"))
            except (ValueError, PermissionError) as error:
                self.send_body(400, render(demo, str(error)).encode(), "text/html; charset=utf-8")
                return
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with HTTPServer(("127.0.0.1", args.port), handler_for(Demo())) as server:
        print(f"Metro O&M is running at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
