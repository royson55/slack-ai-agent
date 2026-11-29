import os
import re
from pathlib import Path

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

load_dotenv(Path(__file__).parent / ".env", override=True)

from agent import run_agent  # your agent from Phases 1-3

app = App(token=os.environ["SLACK_BOT_TOKEN"])

# Memory per Slack thread: each thread is its own conversation
conversations = {}


def ask_agent(text, thread_key):
    history = conversations.setdefault(thread_key, [])
    return run_agent(text, history)


# 1. Someone writes "@Nimbus Assistant ..." in a channel
@app.event("app_mention")
def handle_mention(event, say):
    text = re.sub(r"<@[^>]+>", "", event["text"]).strip()  # remove the @mention
    thread_ts = event.get("thread_ts", event["ts"])          # reply in a thread
    reply = ask_agent(text, thread_ts)
    say(text=reply, thread_ts=thread_ts)


# 2. Someone sends the bot a direct message
@app.event("message")
def handle_direct_message(event, say):
    if event.get("channel_type") != "im" or event.get("bot_id") or event.get("subtype"):
        return  # ignore anything that isn't a normal DM from a person
    thread_ts = event.get("thread_ts", event["ts"])
    reply = ask_agent(event["text"], thread_ts)
    say(text=reply, thread_ts=thread_ts)


# 3. Someone types /ask ...
@app.command("/ask")
def handle_ask(ack, command, respond):
    ack(f"🤔 Thinking about: _{command['text']}_")  # Slack needs a reply within 3 seconds
    reply = ask_agent(command["text"], f"ask-{command['user_id']}")
    respond(reply)


if __name__ == "__main__":
    print("⚡ Nimbus Assistant is running in Slack! Press Ctrl+C to stop.")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()