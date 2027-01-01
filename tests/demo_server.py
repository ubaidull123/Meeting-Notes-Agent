"""Loopback-only, synthetic review walkthrough. Run from the repository root."""
import os
from urllib.parse import urlsplit

import uvicorn
from dotenv import load_dotenv

if __name__ != "__main__":
    raise RuntimeError("Run this standalone demo with python tests/demo_server.py")

load_dotenv()
url = urlsplit(os.environ["DATABASE_URL"])
if url.hostname not in {"localhost", "127.0.0.1"} or url.query or url.path != "/meetings_test":
    raise SystemExit("Use the disposable local meetings_test database from the README.")
os.environ.update(
    ENVIRONMENT="test",
    OPENAI_API_KEY="demo-placeholder",
    LANGSMITH_TRACING="false",
    LANGCHAIN_TRACING_V2="false",
    MAILGUN_API_KEY="",
    RESEND_API_KEY="",
)

from langgraph.types import Command
from test_team_e2e import ProcessingService, StagingWorkflowGraph
from meeting_notes_agent.api.main import app


class Walkthrough:
    """Keep each meeting separate and never record a simulated send as real."""

    def __init__(self):
        self.threads = {}

    def invoke(self, payload, config):
        key = config["configurable"]["thread_id"]
        if not isinstance(payload, Command):
            graph = self.threads[key] = StagingWorkflowGraph()
            summary = "Pilot the new onboarding flow with five teams."
            decisions = ["Start with a small pilot before general release."]
            actions = ["Prepare the pilot checklist."]
            graph.values.update(
                raw_transcription="Start with five teams. Prepare the pilot checklist.",
                cleaned_transcription="Start with five teams. Prepare the pilot checklist.",
                summary=summary, redacted_summary=summary,
                decisions=decisions, redacted_decisions=decisions,
                action_items=actions, redacted_action_items=actions,
                email_draft="Thanks for joining. Please prepare the pilot checklist before Friday.",
            )
        graph = self.threads[key]
        if isinstance(payload, Command) and graph.stage == "email_review":
            if payload.resume["decision"] != "reject_no_instructions":
                raise ValueError("Delivery and revisions disabled. Choose Skip Email.")
        return graph.invoke(payload, config)

    def get_state(self, config):
        return self.threads[config["configurable"]["thread_id"]].get_state(config)


demo = Walkthrough()
ProcessingService.graph = property(lambda self: demo)
uvicorn.run(app, host="127.0.0.1", port=8000)
