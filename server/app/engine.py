"""The conversation. Every kind of call uses this same engine: preview, browser, phone and safety checks.

It takes the caller's words and gives back what to say or do. It knows nothing about sound, browsers or
Twilio. The AI writes most of the small talk. Code says everything that must be exactly right: read-backs,
"you're booked", closed days, and handing over.
"""
import re
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from dataclasses import dataclass

from . import gate as gates, guard, languages, private
from .actions import allowed, follow_up
from .early import Early
from .listening import asks_if_ai, is_clear_yes, is_goodbye, only_asks, sounds_angry, wants_person, without_that_question
from .model import Agent, Caller, Item, Model, ModelDown, Note, Piece, Raw, Tokens, Tool, ToolSpec, Used
from .prompt import system_prompt
from .spoken import Sentences, aloud

MOST_ROUNDS = 4  # how many times the AI may use tools before it has to speak
_OFFERED = re.compile(r"\b(?:anything|something) else\b[^.!?]*\?\s*$|(?:और कुछ|अजून काही)\?\s*$", re.I)
_MUMBLE = re.compile(r"u+h+|h*m+|er+m?|u+m+|huh|sorry|what|pardon|हम्+म?|क्या|काय|हूं|अं")


@dataclass(frozen=True)
class Say:
    text: str


@dataclass(frozen=True)
class Transfer:
    phone: str
    name: str
    why: str


@dataclass(frozen=True)
class HangUp:
    pass


Output = Say | Transfer | HangUp

HAND_OVER = ToolSpec("hand_over", "Bring in a person. Use it when the caller asks for one, or when one of your rules says so.",
                     {"type": "object", "properties": {"why": {"type": "string", "description": "The reason in a few words"}}, "required": ["why"]})
END_CALL = ToolSpec("end_call", "Hang up. Use it only after the caller has finished and you have said goodbye.", {"type": "object", "properties": {}})
NOT_SAVED = Note("The caller did not say a clear yes, so the last request was NOT saved. If they still want it, use the tool again with the current details.")
CHECKING = ("Let me check.", "One moment, I'll have a look.", "Let me look.")
HONEST = "I'm an AI assistant, not a real person."
SAY_AGAIN = "Sorry, could you say that again?"
MESSAGE_OFFER = "I can take a message and pass it on. What's your name, and what's it about?"


def _tool_specs(gate: gates.Gate) -> list[ToolSpec]:
    return [ToolSpec(a.id, a.tells_ai, a.Details.model_json_schema()) for a in allowed(gate.ctx.content)] + [HAND_OVER, END_CALL]


def _words(text: str) -> list[str]:
    return languages.words(text)


def heard_part(said: str, heard: str) -> str:
    """The beginning of `said`, up to where the caller cut in."""
    target, positions = _words(heard), [(languages.norm(m.group()).lower(), m.end()) for m in languages.WORD.finditer(said)]
    for i in range(len(positions) - len(target) + 1):
        if target and [w for w, _ in positions[i: i + len(target)]] == target:
            end = positions[i + len(target) - 1][1]
            return said[: end + (said[end: end + 1] == heard.rstrip()[-1:])]  # with its full stop, if that was reached
    return heard.strip()


class Conversation:
    def __init__(self, gate: gates.Gate, model: Model, *, can_transfer: bool, on_tokens: Callable[[Tokens], None] = lambda t: None) -> None:
        self.gate, self.ctx, self.model = gate, gate.ctx, model
        self.can_transfer, self.on_tokens = can_transfer, on_tokens
        self.items: list[Item] = []
        self.transcript: list[tuple[str, str]] = []
        self.ended = False
        self.wanted_person: str | None = None
        self.trouble = ""  # why the AI could not answer, in words anyone can read
        self._said: list[str] = []
        self._pending_before: gates.Pending | None = None
        self._silences = self._looks = 0
        self._early: Early | None = None
        self._early_in = ""  # its language
        self._word_for_word = self._failed_before = False
        self._only_talked = False  # the AI's last answer used no tool
        self._tried_transfer = self._offered = False
        self._private_next = ""  # the caller named a private detail and may say it next
        self._digit_turns: list[tuple[int, str]] = []
        self._base = self._system = system_prompt(gate.ctx.content, gate.ctx.business, gate.ctx.currency, gate.ctx.now())
        if self.ctx.lang != "en":
            self._system += languages.HOW_TO_TALK[self.ctx.lang]
        self._tools = _tool_specs(gate)
        self._prices = {s.price for s in gate.ctx.content.services if s.price} | {a for f in gate.ctx.content.facts for a in guard.amounts(f.value)}

    @staticmethod
    def is_mumble(text: str) -> bool:
        words = _words(re.sub(r"\b(?:come|say that) again\b", "what", text.lower()))
        return all(_MUMBLE.fullmatch(w) for w in words)

    # What a channel calls --------------------------------------------------------------------------

# Each of these gives back one turn. The caller of a turn closes it with aclosing() to stop it at once.

    def greet(self) -> AsyncIterator[Output]:
        return self._turn(self._just_say(self.ctx.content.spoken_greeting(self.ctx.business)))

    def _speak(self, text: str) -> None:
        """The agent answers in the language the caller is speaking."""
        lang = languages.detect(text, self.ctx.lang, self.ctx.content.languages)
        if self._early and self._early_in != lang:
            self.close()
        if lang != self.ctx.lang:
            self.ctx.lang, self._system = lang, self._prompt(lang)

    def _prompt(self, lang: str) -> str:
        """English needs no word about it until another language was spoken."""
        return self._system if lang == self.ctx.lang else self._base + languages.HOW_TO_TALK[lang]

    def hear(self, text: str) -> AsyncIterator[Output]:
        """The caller finished saying something."""
        if self.ended or not text.strip():
            return self._turn(self._nothing())
        if self.ctx.stopped():
            return self._turn(self._stop_now())
        self._silences = 0
        self._speak(text)
        if self.ctx.lang == "en":  # the listener writes an Indian name in Indian letters, even in an English sentence
            text = languages.in_our_letters(text)
        text, stop, self._private_next = private.hide(text, self._private_next)
        self.ctx.spelled = languages.spelled(text) or self.ctx.spelled
        text = languages.join_letters(text)
        self.transcript.append(("caller", text))
        if self._long_number(text):
            text, stop = private.HIDDEN, True
        self.items.append(Caller(text))
        return self._turn(self._stop_then_answer(text) if stop else self._answer(text))

    def expect(self, text: str) -> None:
        """The caller has probably finished. The AI begins on an answer, so it is ready sooner. Nothing is said, saved or written down, and hear() still decides everything."""
        room = getattr(self.model, "has_room", None)
        if not text.strip() or self.ended or self._word_for_word or self.ctx.stopped() or not room:
            return
        lang = languages.detect(text, self.ctx.lang, self.ctx.content.languages)
        text, pending = languages.join_letters(text), self.gate.pending
        if self.preview(text) != text or private.mostly_digits(text) or wants_person(text) or sounds_angry(text) or asks_if_ai(text) or self._leaving(text) or pending and (self.is_mumble(text) or is_clear_yes(text, pending.read_back)):
            return  # code answers these, or it could be part of a private number
        items = [*self.items, Caller(text), *([NOT_SAVED] if pending else [])]
        if self._early and self._early.answers(items) and self._early_in == lang or not room():
            return
        self.close()
        self._early, self._early_in = Early(self.model.reply(self._prompt(lang), items, self._tools), items), lang

    def _leaving(self, text: str) -> bool:
        last = next((said for who, said in reversed(self.transcript) if who == "agent"), "")
        return is_goodbye(text, offered=bool(_OFFERED.search(last)))

    def close(self) -> None:
        """Throws away an answer that was begun early."""
        if self._early:
            self._early.drop()
            self._early = None

    def preview(self, text: str) -> str:
        """What a live caption may show while the caller is still talking."""
        shown, stop, following = private.hide(text, self._private_next)
        return private.cover_digits(shown, 1 if stop or following else 3)

    def _long_number(self, text: str) -> bool:
        """A card number said over several turns. Everything already kept of it is removed."""
        if not (said := private.mostly_digits(text)):
            self._digit_turns = []
            return False
        self._digit_turns.append((len(self.transcript) - 1, said))
        whole = "".join(d for _, d in self._digit_turns)
        if len(self._digit_turns) < 2 or not private.is_card(whole) or whole[:10] == whole[10:]:  # a phone number, said twice
            return False
        gone = {self.transcript[i][1] for i, _ in self._digit_turns}
        self.transcript = [(who, private.HIDDEN if who == "caller" and said in gone else said) for who, said in self.transcript]
        self.items = [Caller(private.HIDDEN) if isinstance(i, Caller) and i.text in gone else i for i in self.items]
        return True

    def press(self, digit: str) -> AsyncIterator[Output]:
        if self.ended:
            return self._turn(self._nothing())
        if self.ctx.stopped():
            return self._turn(self._stop_now())
        self._silences = 0
        used = digit == "0" or digit == "1" and self.gate.pending  # any other key could be part of a card number
        self.transcript.append(("caller", f"Pressed {digit}" if used else "Pressed a key"))
        if digit == "1" and self.gate.pending:
            return self._turn(self._confirm("1", keypad=True))
        if digit == "0":
            return self._turn(self._hand_over("The caller pressed 0."))
        return self._turn(self._repeat() if self.gate.pending else self._nothing())

    def _keep_heard(self, heard: str) -> str:
        """Trims the last reply to the words that were heard. Older replies are never touched."""
        kept = heard_part(" ".join(self._said), heard)
        last = next(i for i in reversed(range(len(self.items))) if isinstance(self.items[i], Agent))
        self.items[last] = Agent(kept or "(interrupted before saying anything)")
        line = next(i for i in reversed(range(len(self.transcript))) if self.transcript[i][0] == "agent")
        self.transcript[line: line + 1] = [("agent", kept)] if kept or line < len(self.transcript) - 1 else []
        self._said = [kept] if kept else []
        return kept

    def interrupted(self, heard: str) -> None:
        """The caller cut in. Keep only the words they heard, and drop a request they did not hear in full."""
        pending = self.gate.pending
        if not self._said:  # it was still thinking, so there is nothing to trim
            if pending is not self._pending_before:
                self.gate.drop("interrupted")
            return
        said = " ".join(self._said)
        kept = self._keep_heard(heard)
        if kept != said:  # they cut into a goodbye because they have more to say
            self.ended = False
        if pending and " ".join(_words(pending.read_back)) not in " ".join(_words(kept)):
            self.gate.drop("interrupted")

    def cut_off(self, heard: str) -> None:
        """The connection dropped. A request waiting for a yes stays, because back() reads it out again in full."""
        if self._said:
            self._keep_heard(heard)

    def back(self) -> AsyncIterator[Output]:
        """The caller is connected again."""
        if self.gate.pending:
            return self._turn(self._just_say(self.ctx.t("Sorry, we got cut off. {read_back} {question}", read_back=self.gate.pending.read_back, question=self.gate.pending.question)))
        if not any(who == "caller" for who, _ in self.transcript):
            return self.greet()
        return self._turn(self._just_say("Sorry, we got cut off for a moment. What were you saying?"))

    def unclear(self) -> AsyncIterator[Output]:
        return self._turn(self._just_say("Sorry, I didn't catch that. Could you say it again?"))

    def silence(self) -> AsyncIterator[Output]:
        if self.ended:
            return self._turn(self._nothing())
        self._silences += 1
        return self._turn(self._just_say("Are you still there?") if self._silences == 1 else self._goodbye("I'll let you go now, but call back any time. Goodbye."))

    def transfer_failed(self) -> AsyncIterator[Output]:
        name = self.ctx.contact[0] if self.ctx.contact else "someone"
        said = "Sorry, nobody could pick up. {offer}" if name == "someone" else "Sorry, {name} didn't pick up. {offer}"
        self.items.append(Note("The transfer was not answered. Take a message."))
        return self._turn(self._just_say(self.ctx.t(said, name=name, offer=self.ctx.t(MESSAGE_OFFER))))

    def time_warning(self) -> AsyncIterator[Output]:
        return self._turn(self._nothing() if self.ended else self._just_say("We have about half a minute left on this call. If there's more to sort out, tell me your name and I'll pass on a message."))

    def time_up(self) -> AsyncIterator[Output]:
        return self._turn(self._nothing() if self.ended else self._goodbye("I have to end the call here. Thanks for calling. Goodbye."))

    # One turn --------------------------------------------------------------------------------------

    def _turn(self, steps: AsyncIterator[Output]) -> AsyncIterator[Output]:
        """One turn. It remembers what was said even if the caller cuts it short."""
        self._said, self._pending_before = [], self.gate.pending
        return self._run(steps)

    async def _run(self, steps: AsyncIterator[Output]) -> AsyncIterator[Output]:
        try:
            async with aclosing(steps):
                async for out in steps:
                    if isinstance(out, Say):
                        lang = self.ctx.lang
                        ours = languages.t(lang, out.text) if lang != "en" and out.text in languages.PHRASES else out.text
                        safe = guard.keep_private(ours, " ".join(self._said), self.ctx.t(guard.PRIVATE))
                        out = Say(aloud(safe, self.ctx.today()) if lang == "en" else languages.aloud(safe, self.ctx.today(), lang))
                        if not out.text:
                            continue
                        self._said.append(out.text)
                    elif isinstance(out, HangUp):
                        self.ended = True
                    yield out
        finally:
            self.items = [Used(i.calls, i.answers) if isinstance(i, Used) else i for i in self.items]
            if self._said:
                self.items.append(Agent(" ".join(self._said)))
                self.transcript.append(("agent", " ".join(self._said)))

    async def _nothing(self) -> AsyncIterator[Output]:
        return
        yield

    async def _just_say(self, text: str) -> AsyncIterator[Output]:
        yield Say(text)

    async def _goodbye(self, text: str) -> AsyncIterator[Output]:
        yield Say(text)
        yield HangUp()

    async def _stop_now(self) -> AsyncIterator[Output]:
        """The business was suspended during the call. Whatever was waiting for a yes is dropped."""
        self.gate.drop("suspended")
        async for out in self._goodbye("I have to end the call here. Goodbye."):
            yield out

    async def _stop_then_answer(self, text: str) -> AsyncIterator[Output]:
        yield Say(guard.STOP)
        self.items.append(Note("The caller has just been told not to share private details. Don't say it again. Answer the rest of what they said, or ask how you can help."))
        more = False
        async with aclosing(self._answer(text)) as steps:
            async for out in steps:
                if isinstance(out, Say) and (guard.warns_again(out.text) or out.text == SAY_AGAIN):
                    continue
                more = True
                yield out
        if not more:
            yield Say("How can I help you today?")

    async def _answer(self, text: str) -> AsyncIterator[Output]:
        if self._word_for_word:
            follow_up(self.ctx, None, self.ctx.caller, self._own_words())
            yield Say("Thank you. I've passed that on. Goodbye.")
            yield HangUp()
            return
        again = None
        if self.gate.pending:
            if self.is_mumble(text):
                async for out in self._repeat():
                    yield out
                return
            result = self.gate.confirm(self.gate.pending.id, text, heard=True)
            if not isinstance(result, gates.NotConfirmed):
                async for out in self._confirmed(result, leaving=is_goodbye(text)):
                    yield out
                return
            if only_asks(text) and not self._names_another_service(text):
                again = self.gate.pending
            self.gate.drop("not confirmed")
            self.items.append(NOT_SAVED)
        if self._leaving(text):
            async for out in self._goodbye(self._last_words()):
                yield out
            return
        if asks_if_ai(text):
            yield Say(HONEST)
            text = without_that_question(text)
            if not text:
                async for out in self._read_again(again) if again else self._just_say(self._last_question()):
                    yield out
                return
            self.items.append(Note("The caller has just been told that you are an AI assistant. Don't say it again. Answer the rest of what they said."))
        angry = sounds_angry(text) and any(h.when == "angry" for h in self.ctx.content.handover)
        if (angry or wants_person(text)) and not (self.wanted_person and self._tried_transfer):
            async for out in self._hand_over("The caller is upset." if angry else "The caller asked for a person.", angry):
                yield out
            return
        self._only_talked = False
        async with aclosing(self._ask_ai()) as steps:
            async for out in steps:
                if again and not self.gate.pending and self._said and isinstance(out, Say) and out.text.rstrip().endswith("?"):
                    continue  # the read-back that follows asks its own question
                yield out
        if again and self._only_talked:
            async for out in self._read_again(again):
                yield out

    def _names_another_service(self, text: str) -> bool:
        return any(s.name.lower() in text.lower() and s.name.lower() not in self.gate.pending.read_back.lower() for s in self.ctx.content.services)

    def _last_question(self) -> str:
        """What the agent had just asked, so a side question does not lose the thread."""
        last = next((said for who, said in reversed(self.transcript) if who == "agent"), "")
        return re.split(r"(?<=[.!?।])\s+", last)[-1] if last.endswith("?") else "How can I help?"

    async def _read_again(self, old: gates.Pending) -> AsyncIterator[Output]:
        """The caller only asked something, so the same request comes back, in full, for a yes."""
        result = self.gate.again(old)
        yield Say(f"{result.pending.read_back} {result.pending.question}" if isinstance(result, gates.ReadBack) else result.say)

    # Confirming ------------------------------------------------------------------------------------

    async def _repeat(self) -> AsyncIterator[Output]:
        yield Say(self.ctx.t("Sorry, I want to get this right. {read_back} Say yes if that's correct, or press 1 on your keypad.", read_back=self.gate.pending.read_back))

    async def _confirm(self, answer: str, keypad: bool) -> AsyncIterator[Output]:
        async for out in self._confirmed(self.gate.confirm(self.gate.pending.id, answer, heard=True, keypad=keypad)):
            yield out

    def _last_words(self) -> str:
        """Nobody should hang up believing that something was saved when it was not."""
        if not self.gate.unfinished:
            return "Thank you for calling. Goodbye." if self.gate.saved else "Thanks for calling. Goodbye."
        if self.gate.saved:
            return "Okay, I haven't saved that last part, then. Goodbye."
        return {"book_appointment": "Okay, nothing's been booked, then. Goodbye.", "change_appointment": "Okay, nothing's been changed, then. Goodbye."}.get(self.gate.unfinished, "Okay, I haven't passed anything on, then. Goodbye.")

    async def _confirmed(self, result, leaving: bool = False) -> AsyncIterator[Output]:
        if isinstance(result, gates.Saved):
            self.items.append(Note(f"Saved: {result.say}"))
            if leaving:
                async for out in self._goodbye(self.ctx.t("{said} Goodbye.", said=result.say)):
                    yield out
                return
            yield Say(self.ctx.t("{said} Anything else?", said=result.say))
        else:
            yield Say(result.say)

    # A person --------------------------------------------------------------------------------------

    async def _hand_over(self, why: str, upset: bool = False, first: str = "Of course.") -> AsyncIterator[Output]:
        self.wanted_person = why
        self.gate.drop("handed over")
        first = self.ctx.t("I'm sorry about that." if upset else first)
        if self.ctx.contact and self.can_transfer and not self._tried_transfer:
            self._tried_transfer = True
            name, phone = self.ctx.contact
            yield Say(self.ctx.t("{first} I'll put you through now." if name == "someone" else "{first} I'll put you through to {name} now.", first=first, name=name))
            yield Transfer(phone, name, why)
        else:
            self._tried_transfer = True
            sorry = f"{first} " if upset else ""
            again = "I hear you, and I'm sorry there's nobody I can put on right now. Tell me your name and what it's about, and I'll pass it on. What's your name?"
            yield Say(again if self._offered else sorry + self.ctx.t("I can't put you through right now, but {offer}", offer=self.ctx.t(MESSAGE_OFFER)))
            self._offered = True

    def _own_words(self) -> str:
        """What the caller has said, for a message that nobody could sort out for them."""
        said = [text.rstrip(" .") for who, text in self.transcript if who == "caller"]
        kept = [text for i, text in enumerate(said) if text and text not in said[:i]]
        while len(kept) > 1 and len(". ".join(kept)) > 600:
            kept.pop(0)
        return ". ".join(kept)[-600:] + "." * self.transcript[-1][1].rstrip().endswith(".")

    async def _ai_is_down(self, for_good: bool) -> AsyncIterator[Output]:
        """No AI, so code does the one thing that still helps. The first time, the caller only says it once more, and nothing they told us is lost."""
        if not for_good and not self._failed_before:
            self._failed_before = True
            yield Say("Sorry, could you say that once more?")
            return
        if self.ctx.contact and self.can_transfer and not self._tried_transfer:
            async for out in self._hand_over("The AI was not available.", first="Sorry, I'm having trouble on my side."):
                yield out
            return
        self._word_for_word = True
        yield Say("Sorry, I'm having trouble on my side. Tell me your name, your number and what you need, and I'll pass it on word for word.")

    # The AI ----------------------------------------------------------------------------------------

    def _reply(self) -> AsyncIterator[Piece]:
        early, self._early = self._early, None
        if early and early.answers(self.items):
            return early.pieces()
        if early:
            early.drop()
        return self.model.reply(self._system, self.items, self._tools)

    async def _ask_ai(self) -> AsyncIterator[Output]:
        try:
            for turn in range(MOST_ROUNDS):
                calls: list[Tool] = []
                raw, sentences, before = None, Sentences(), len(self._said)
                # Closed at once when the caller cuts in, so no more is written or paid for.
                async with aclosing(self._reply()) as reply:
                    async for piece in reply:
                        if isinstance(piece, Tokens):
                            self.on_tokens(piece)
                        elif isinstance(piece, Raw):
                            raw = piece.content
                        elif isinstance(piece, Tool):
                            calls.append(piece)
                        else:
                            for sentence in sentences.add(piece):
                                if guard.promises_transfer(sentence):
                                    async for out in self._hand_over("The agent offered a person."):
                                        yield out
                                    return
                                yield Say(guard.check(sentence, self.gate.saved, self._prices))
                if last := sentences.rest():
                    if guard.promises_transfer(last):
                        async for out in self._hand_over("The agent offered a person."):
                            yield out
                        return
                    yield Say(guard.check(last, self.gate.saved, self._prices))
                if not calls:
                    self._only_talked = turn == 0 and len(self._said) > before
                    if len(self._said) == before:
                        yield Say(SAY_AGAIN)
                    return
                answers, finish = [], None
                for call in calls:
                    if finish:  # the caller has only heard the first one, so nothing else may wait for their yes
                        answers.append("Not looked at. One request at a time. Use the tool again after this one is settled.")
                        continue
                    answer, outs, finish = self._use(call)
                    answers.append(answer)
                    for out in outs:
                        yield out
                self.items.append(Used(calls, answers, raw))
                if finish:
                    async for out in finish:
                        yield out
                    return
        except ModelDown as e:
            self.trouble = str(e)
            async for out in self._ai_is_down(for_good=e.for_good):
                yield out
            return
        yield Say(self.ctx.t("I'm having trouble with that one, but {offer}", offer=self.ctx.t(MESSAGE_OFFER)))

    def _use(self, call: Tool) -> tuple[str, list[Output], AsyncIterator[Output] | None]:
        """What to tell the AI, what to say now, and how to end the turn if it should end here."""
        if call.name == END_CALL.name:
            return "The call is ending.", [], self._end_call()
        if call.name == HAND_OVER.name:
            return "The system is handling this and will tell you what happens.", [], self._hand_over(str(call.given.get("why") or "The agent asked for help."))
        match self.gate.request(call.name, private.hide_all(call.given)):
            case gates.Blocked():
                return "Not allowed. You cannot do this. Tell the caller so, and offer to take a message.", [], None
            case gates.NeedsDetail(ask, say) if say:
                asked = self._said and self._said[-1].endswith("?")
                return f"{ask} The caller has just been asked.", [], self._nothing() if asked else self._just_say(say)
            case gates.NeedsDetail(ask):
                return ask, [], None
            case gates.Found(facts, first):
                self._looks += 1  # the AI has to be asked once more, so the caller hears that something is being looked up
                return facts, [Say(first)] if first else [] if self._said else [Say(CHECKING[self._looks % len(CHECKING) - 1])], None
            case gates.ReadBack(p):
                return "NOT saved yet. The system has read the details back and is waiting for a clear yes.", [], self._just_say(f"{p.read_back} {p.question}")
            case gates.AlreadySaved(say):
                return "This was already saved earlier, so nothing was saved again.", [], self._just_say(say)
            case gates.Unavailable(say):
                return f"Not possible. The caller was told: {say}", [], self._just_say(say)
        raise AssertionError("The gate gave an answer the engine does not know")

    async def _end_call(self) -> AsyncIterator[Output]:
        if not self._said:
            yield Say("Thanks for calling. Goodbye.")
        yield HangUp()
