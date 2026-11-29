import os
import re
import json
import uuid
import threading
from pathlib import Path

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv(Path(__file__).parent / ".env", override=True)

from agent import run_agent  # your agent from Phases 1-3
from audit import log_event
from guard import check_message

app = App(token=os.environ["SLACK_BOT_TOKEN"])

conversations = {}   # memory per Slack thread
pending = {}         # approvals waiting for a click

TOOL_LABELS = {
    "create_task": "📝 Create a task",
    "complete_task": "✔️ Mark a task as done",
}
APPROVAL_TIMEOUT = 300  # seconds (5 minutes)

BLOCKED_REPLY = (
    "🛡️ I can't help with that. It looks like an attempt to change "
    "my instructions or access secrets. If this was a mistake, please rephrase."
)


# ---------- Approval card ----------
def make_approver(say, thread_ts):
    """Returns a function the agent calls to ask a human for permission."""

    def approve(tool_name, arguments_json):
        approval_id = str(uuid.uuid4())
        event = threading.Event()
        pending[approval_id] = {"event": event, "approved": False}

        args = json.loads(arguments_json or "{}")
        lines = []
        for key, value in args.items():
            lines.append(f"• *{key.capitalize()}:* {value}")
        details = "\n".join(lines) or "_No details_"

        label = TOOL_LABELS.get(tool_name, tool_name)
        summary = f"🛑 *Approval needed*\nI'd like to *{label}*:\n{details}"

        approve_button = {
            "type": "button",
            "text": {"type": "plain_text", "text": "✅ Approve"},
            "style": "primary",
            "action_id": "approve_action",
            "value": approval_id,
        }
        reject_button = {
            "type": "button",
            "text": {"type": "plain_text", "text": "❌ Reject"},
            "style": "danger",
            "action_id": "reject_action",
            "value": approval_id,
        }
        note = "Nothing happens until someone approves. Expires in 5 minutes."

        say(
            thread_ts=thread_ts,
            text=f"Approval needed: {tool_name}",
            blocks=[
                {"type": "section", "text": {"type": "mrkdwn", "text": summary}},
                {"type": "actions", "elements": [approve_button, reject_button]},
                {"type": "context", "elements": [{"type": "mrkdwn", "text": note}]},
            ],
        )

        answered = event.wait(timeout=APPROVAL_TIMEOUT)  # wait for a click
        approved = answered and pending[approval_id]["approved"]
        if not answered:
            log_event("approval_expired", tool=tool_name, arguments=arguments_json)
        pending.pop(approval_id, None)
        return approved

    return approve


def handle_decision(ack, body, client, approved):
    ack()
    approval_id = body["actions"][0]["value"]
    user = body["user"]["id"]
    item = pending.get(approval_id)

    first_block = body["message"]["blocks"][0]["text"]["text"]
    original = first_block.replace("🛑 *Approval needed*", "").strip()

    if item is None:
        status = "⌛ This request expired."
    elif approved:
        status = f"✅ *Approved* by <@{user}>"
    else:
        status = f"❌ *Rejected* by <@{user}>"

    # Audit log: who decided, and what
    log_event(
        "approval_decision",
        decided_by=user,
        decision="approved" if approved else "rejected",
        expired=item is None,
        request=original,
    )

    # Replace the buttons with the decision, so nobody can click twice
    client.chat_update(
        channel=body["channel"]["id"],
        ts=body["message"]["ts"],
        text=status,
        blocks=[
            {"type": "section", "text": {"type": "mrkdwn", "text": original}},
            {"type": "context", "elements": [{"type": "mrkdwn", "text": status}]},
        ],
    )

    if item:
        item["approved"] = approved
        item["event"].set()  # wake up the waiting agent


@app.action("approve_action")
def on_approve(ack, body, client):
    handle_decision(ack, body, client, approved=True)


@app.action("reject_action")
def on_reject(ack, body, client):
    handle_decision(ack, body, client, approved=False)


# ---------- Talking to the agent ----------
def ask_agent(text, thread_key, approver, user):
    history = conversations.setdefault(thread_key, [])
    log_event("user_message", user=user, text=text[:200])

    # Security: block obvious prompt-injection attempts
    matched = check_message(text)
    if matched:
        log_event(
            "blocked_prompt_injection",
            user=user,
            text=text[:200],
            pattern=matched,
        )
        return BLOCKED_REPLY

    return run_agent(text, history, approve=approver, user=user)


@app.event("app_mention")
def handle_mention(event, say):
    text = re.sub(r"<@[^>]+>", "", event["text"]).strip()
    thread_ts = event.get("thread_ts", event["ts"])
    approver = make_approver(say, thread_ts)
    reply = ask_agent(text, thread_ts, approver, event.get("user"))
    say(text=reply, thread_ts=thread_ts)


@app.event("message")
def handle_direct_message(event, say):
    if event.get("channel_type") != "im":
        return
    if event.get("bot_id") or event.get("subtype"):
        return
    thread_ts = event.get("thread_ts", event["ts"])
    approver = make_approver(say, thread_ts)
    reply = ask_agent(event["text"], thread_ts, approver, event.get("user"))
    say(text=reply, thread_ts=thread_ts)


@app.command("/ask")
def handle_ask(ack, command, say, respond):
    ack(f"🤔 Thinking about: _{command['text']}_")
    approver = make_approver(say, None)
    thread_key = f"ask-{command['user_id']}"
    reply = ask_agent(command["text"], thread_key, approver, command["user_id"])
    respond(reply)


if __name__ == "__main__":
    print("⚡ Nimbus Assistant is running in Slack! Press Ctrl+C to stop.")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()