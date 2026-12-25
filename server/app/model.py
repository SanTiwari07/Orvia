"""The AI behind a small interface, so it can be swapped. Tests use a scripted stand-in that costs nothing."""
import contextlib
import json
import logging
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

import anthropic
import httpx2

from .settings import FREE_MODELS

log = logging.getLogger(__name__)


# What a conversation is made of
@dataclass(frozen=True)
class Caller:
    text: str


@dataclass(frozen=True)
class Agent:
    text: str


@dataclass(frozen=True)
class Note:
    """Something the system knows, such as "that booking was not saved"."""

    text: str


@dataclass(frozen=True)
class Tool:
    name: str
    given: dict
    id: str = "t1"


@dataclass(frozen=True)
class Used:
    """Tools the AI asked for, and what the system answered."""

    calls: list[Tool]
    answers: list[str]
    raw: Any = field(default=None, compare=False)  # the provider's own copy, only needed until the turn ends


Item = Caller | Agent | Note | Used


# What the AI sends back
@dataclass(frozen=True)
class Tokens:
    fresh: int = 0
    cache_read: int = 0
    cache_write: int = 0
    out: int = 0


@dataclass(frozen=True)
class Raw:
    content: Any


Piece = str | Tool | Tokens | Raw


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    schema: dict


class ModelDown(Exception):
    """The AI could not answer."""

    for_good = False  # True when asking again in this call is pointless


class Model(Protocol):
    name: str

    def reply(self, system: str, items: Sequence[Item], tools: Sequence[ToolSpec]) -> AsyncIterator[Piece]: ...


class Down:
    """In a script: the AI fails here."""


class ScriptedModel:
    """Says exactly what a test tells it to, one entry for each time it is asked."""

    name = "scripted"

    def __init__(self, script: Sequence[Sequence[Piece] | Down]) -> None:
        self.script = list(script)
        self.seen: list[list[Item]] = []
        self.systems: list[str] = []
        self.tools: list[list[str]] = []

    async def reply(self, system, items, tools):
        self.seen.append(list(items))
        self.systems.append(system)
        self.tools.append([t.name for t in tools])
        if not self.script:
            raise AssertionError(f"The AI was asked for something this script does not cover, after: {items[-1]}")
        entry = self.script.pop(0)
        if isinstance(entry, Down):
            raise ModelDown
        for piece in entry:
            yield piece


def to_messages(items: Sequence[Item]) -> list[dict]:
    """Turns our conversation into Claude's format.

    Claude needs the caller first, and accepts a system note only straight after a caller's turn
    and before its own. Notes that fall anywhere else are folded into the next caller turn.
    """
    messages: list[dict] = [{"role": "user", "content": [{"type": "text", "text": "(The call has connected.)"}]}]

    def user(blocks: list[dict]) -> None:
        if messages[-1]["role"] == "user":
            messages[-1]["content"] += blocks
        else:
            messages.append({"role": "user", "content": blocks})

    for i, item in enumerate(items):
        match item:
            case Caller(text):
                user([{"type": "text", "text": text}])
            case Agent(text):
                if messages[-1]["role"] == "assistant":
                    messages[-1]["content"] = [*messages[-1]["content"], {"type": "text", "text": text}]
                else:
                    messages.append({"role": "assistant", "content": [{"type": "text", "text": text}]})
            case Note(text):
                after_caller = i > 0 and isinstance(items[i - 1], Caller)
                before_agent = i + 1 == len(items) or isinstance(items[i + 1], Agent | Used)
                if after_caller and before_agent:
                    messages.append({"role": "system", "content": f"From the booking system: {text}"})
                else:
                    user([{"type": "text", "text": f"(From the system, not the caller: {text})"}])
            case Used(calls, answers, raw):
                messages.append({"role": "assistant", "content": raw or [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.given} for c in calls]})
                messages.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": c.id, "content": a} for c, a in zip(calls, answers, strict=True)]})
    return messages


class ClaudeModel:
    """Claude, streamed, so the first sentence can be spoken before the reply is finished."""

    MAX_TOKENS = 1024  # short spoken replies, with room for a little thinking first

    def __init__(self, name: str, api_key: str, **options: Any) -> None:
        self.name = name
        self._client = anthropic.AsyncAnthropic(api_key=api_key, base_url="https://api.anthropic.com", timeout=15, max_retries=1, **options)

    async def reply(self, system, items, tools):
        used = Tokens()
        try:
            async with self._client.messages.stream(
                model=self.name,
                max_tokens=self.MAX_TOKENS,
                output_config={"effort": "low"},  # a caller is waiting, so think as little as possible
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                tools=[{"name": t.name, "description": t.description, "input_schema": t.schema} for t in tools],
                messages=to_messages(items),
            ) as stream:
                async for event in stream:
                    if event.type == "message_start":
                        u = event.message.usage
                        yield Tokens(u.input_tokens, u.cache_read_input_tokens or 0, u.cache_creation_input_tokens or 0)  # counted now, in case the caller cuts in
                    elif event.type == "message_delta":
                        used = Tokens(out=event.usage.output_tokens)
                    elif event.type == "text":
                        yield event.text
                final = await stream.get_final_message()
        except (anthropic.APIError, ValueError) as e:  # ValueError: a tool request that is not valid JSON
            log.warning("The AI did not answer: %s", type(e).__name__)
            yield used
            raise ModelDown from e
        yield used
        if final.stop_reason in ("refusal", "max_tokens"):
            log.warning("The AI stopped early: %s", final.stop_reason)
            raise ModelDown
        calls = [b for b in final.content if b.type == "tool_use"]
        if calls:
            yield Raw([b.model_dump(exclude_none=True) for b in final.content])
            for b in calls:
                yield Tool(b.name, dict(b.input), b.id)


def to_steps(items: Sequence[Item]) -> list[dict]:
    """Turns our conversation into Google's format.

    Google wants its own steps back exactly as it sent them, but only the current turn still has them.
    Older requests are told as notes instead.
    """
    steps: list[dict] = [{"type": "user_input", "content": [{"type": "text", "text": "(The call has connected.)"}]}]

    def add(kind: str, text: str) -> None:
        if steps[-1]["type"] == kind:
            steps[-1]["content"].append({"type": "text", "text": text})
        else:
            steps.append({"type": kind, "content": [{"type": "text", "text": text}]})

    for item in items:
        match item:
            case Caller(text):
                add("user_input", text)
            case Agent(text):
                add("model_output", text)
            case Note(text):
                add("user_input", f"(From the system, not the caller: {text})")
            case Used(calls, answers, None):
                for c, a in zip(calls, answers, strict=True):
                    add("user_input", f"(From the system, not the caller: you used {c.name} with {json.dumps(c.given, ensure_ascii=False)}. It answered: {a})")
            case Used(calls, answers, raw):
                steps += raw
                steps += [{"type": "function_result", "call_id": c.id, "name": c.name, "result": [{"type": "text", "text": a}]} for c, a in zip(calls, answers, strict=True)]
    return steps


class _Reply:
    """Puts Google's streamed steps back together."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.status, self.usage = "", {}
        self._arguments: dict[int, str] = {}

    def read(self, event: dict) -> str:
        """Returns words to say, if this piece has any."""
        match event["event_type"]:
            case "step.start":
                self.steps.append(dict(event["step"]))
            case "step.delta":
                step, delta = self.steps[event["index"]], event["delta"]
                match delta["type"]:
                    case "text":
                        content = step.setdefault("content", [])
                        if not content:
                            content.append({"type": "text", "text": ""})
                        content[-1]["text"] += delta["text"]
                        return delta["text"]
                    case "thought_signature":
                        step["signature"] = delta["signature"]
                    case "arguments_delta":
                        self._arguments[event["index"]] = self._arguments.get(event["index"], "") + delta["arguments"]
            case "interaction.completed":
                self.status, self.usage = event["interaction"]["status"], event["interaction"].get("usage", {})
            case "error":
                self.status = "error"
        return ""

    def finish(self) -> list[Tool]:
        for i, text in self._arguments.items():
            self.steps[i]["arguments"] = json.loads(text)
        return [Tool(s["name"], dict(s["arguments"]), s["id"]) for s in self.steps if s["type"] == "function_call"]


class GeminiModel:
    """Google's free Gemini, streamed. Google may use and read what it is sent, so only made-up demo businesses may have it."""

    HOST = "https://generativelanguage.googleapis.com/"  # fixed, so the key cannot be sent anywhere else
    ADDRESS = HOST + "v1beta/interactions"
    MAX_TOKENS = 1024
    read_by_others = True

    def __init__(self, name: str, api_key: str, http: httpx2.AsyncClient | None, requests) -> None:
        self.name, self._key, self._http, self._requests = name, api_key, http, requests

    def has_room(self) -> bool:
        """An AI with this may be asked early, before the caller has quite finished. A paid one is not, because some of those answers are thrown away."""
        return self._requests.has_room()

    async def warm(self) -> None:
        """Opens the line to Google while the call rings, which saves a moment on the first answer. It sends no key and no words."""
        with contextlib.suppress(httpx2.HTTPError):
            await self._http.get(self.HOST, timeout=4)

    async def reply(self, system, items, tools):
        await self._requests.take()
        body = {
            "model": self.name, "stream": True, "store": False, "system_instruction": system, "input": to_steps(items),
            "tools": [{"type": "function", "name": t.name, "description": t.description, "parameters": t.schema} for t in tools],
            "generation_config": {"thinking_level": FREE_MODELS[self.name], "max_output_tokens": self.MAX_TOKENS},  # a caller is waiting, so think as little as possible
        }
        reply = _Reply()
        try:
            async with self._http.stream("POST", self.ADDRESS, json=body, headers={"x-goog-api-key": self._key}, timeout=httpx2.Timeout(10, connect=4)) as answer:
                if answer.status_code == 429:
                    raise self._requests.refused()
                if answer.status_code != 200:
                    log.warning("The AI refused with %s", answer.status_code)
                    raise ModelDown("The AI refused to answer. The System page in admin says what to fix.")
                async for line in answer.aiter_lines():
                    if line.startswith("data: ") and line != "data: [DONE]" and (words := reply.read(json.loads(line[6:]))):
                        yield words
            calls = reply.finish()
        except (httpx2.HTTPError, ValueError, KeyError, IndexError, TypeError) as e:  # the last four: an answer that is not in the format Google describes
            log.warning("The AI did not answer: %s", type(e).__name__)
            raise ModelDown("The AI didn't answer. Try again in a few minutes.") from e
        u = reply.usage
        cached = u.get("total_cached_tokens", 0)
        yield Tokens(u.get("total_input_tokens", 0) - cached, cached, 0, u.get("total_output_tokens", 0) + u.get("total_thought_tokens", 0))
        if reply.status not in ("completed", "requires_action"):
            log.warning("The AI stopped early: %s", reply.status or "no ending")
            raise ModelDown("The AI didn't finish its answer. Try again in a few minutes.")
        if calls:
            yield Raw(reply.steps)
            for c in calls:
                yield c
