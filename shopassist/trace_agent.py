import json
from datetime import datetime
from dotenv import load_dotenv
from anthropic import Anthropic
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from span_tree import SpanTree

load_dotenv()
COLLECTOR = SpanTree()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(COLLECTOR))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("shopassist")
client = Anthropic()

MODEL = "claude-haiku-5-5"
KNOWLEDGE = (open("policy.txt").read() + "\n\nHELP CENTER\n"
             + open("help_center.json").read())
RULES = ("Answer in one sentence from the store's rules"
         " below.\n\n" + KNOWLEDGE)
ASK_TOOL = {"name": "ask_help_center",
            "description": "A question about a store rule.",
            "input_schema": {"type": "object", "properties": {
                "question": {"type": "string"}}}}
QUESTIONS = ["Can I return a lamp I lost the remote for?",
             "Is gift wrapping free?",
             "Do you ship to Canada?"]


@tracer.start_as_current_span("help-center subagent")
def help_center(question):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    response = client.messages.create(
        model=MODEL, max_tokens=1000,
        output_config={"effort": "low"},
        system=[{"type": "text", "text": RULES,
                 "cache_control": {"type": "ephemeral"}},
                {"type": "text", "text": "Current time: " + now}],
        messages=[{"role": "user", "content": question}],
    )
    return response.content[-1].text


@tracer.start_as_current_span("coordinator")
def coordinator(question):
    messages = [{"role": "user", "content": question}]
    while True:
        response = client.messages.create(
            model=MODEL, max_tokens=1000,
            output_config={"effort": "low"}, tools=[ASK_TOOL],
            system="You are ShopAssist. Ask the help center about"
                   " store rules. Answer in one sentence.",
            messages=messages,
        )
        messages.append({"role": "assistant",
                         "content": response.content})
        if response.stop_reason != "tool_use":
            return response.content[-1].text
        call = [b for b in response.content
                if b.type == "tool_use"][0]
        answer = help_center(call.input["question"])
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": call.id,
             "content": answer}]})


for question in QUESTIONS:
    print(question, "->", coordinator(question))
COLLECTOR.report()
