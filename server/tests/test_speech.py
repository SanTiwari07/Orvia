"""Deepgram's messages, spoken by a stand-in on this computer. Nothing here reaches the internet."""
import asyncio

import pytest

from app import practice, speech
from app.speech import DeepgramEars, DeepgramVoice, Finished, Heard, SpeechDown, VOICE_MS, words_played

pytestmark = pytest.mark.anyio
LOUD, QUIET = practice.tone("x" * 10)[: 2560], bytes(2560)  # 80 milliseconds


@pytest.fixture
async def deepgram():
    async with practice.StandIn({}) as made:
        yield made


async def talk(ears, seconds, sound=LOUD):
    for _ in range(round(seconds / 0.08)):
        await ears.hear(sound)


async def test_words_arrive_while_the_caller_talks_and_a_turn_ends(deepgram):
    deepgram.lines["a"] = ["Friday at eleven please"]
    ears = DeepgramEars("a-key", f"{deepgram.address}/v2/listen/a")
    await ears.open()
    await talk(ears, 1)
    await talk(ears, 1, QUIET)
    heard = []
    async for h in ears.words():
        heard.append(h)
        if h.done:
            break
    assert heard[0] == Heard("Friday at", False, 0.95) and heard[-1] == Heard("Friday at eleven please", True, 0.95)
    path, options, key = deepgram.asked[0]
    assert options == {"model": "flux-general-en", "encoding": "linear16", "sample_rate": "16000", "mip_opt_out": "true",
                       "eot_threshold": "0.8", "eager_eot_threshold": "0.5", "eot_timeout_ms": "3000"} and key == "Token a-key"
    await ears.close()


async def heard_until_done(ears):
    heard = []
    async for h in ears.words():
        heard.append(h)
        if h.done:
            return heard


async def test_an_early_sign_comes_before_the_end_and_going_on_takes_it_back(deepgram):
    deepgram.lines["a"] = ["Friday at eleven please"]
    ears = DeepgramEars("k", f"{deepgram.address}/v2/listen/a")
    await ears.open()
    await talk(ears, 1)
    await talk(ears, 1, QUIET)
    heard = await heard_until_done(ears)
    early = next(i for i, h in enumerate(heard) if h.likely)
    assert 0 < early < len(heard) - 1 and {h.text for h in heard[early:]} == {"Friday at eleven please"} and not any(h.done for h in heard[:-1])
    await ears.close()


async def test_deepgram_is_told_the_words_this_business_uses(deepgram):
    ears = DeepgramEars("k", f"{deepgram.address}/v2/listen/a", ["Glow Hair Salon", "balayage", "Balayage", " ", "x" * 200, "Maya & Co; keyterm=no"] + [f"service {i}" for i in range(90)])
    await ears.open()
    sent = deepgram.asked[0][1]["keyterm"]
    assert sent[:3] == ["Glow Hair Salon", "balayage", "Maya & Co; keyterm=no"] and len(sent) == speech.MOST_WORDS and deepgram.asked[0][1]["mip_opt_out"] == "true"
    await ears.close()


@pytest.mark.parametrize("languages, model, hints", [(["en"], "flux-general-en", None), (["en", "hi"], "flux-general-multi", ["en", "hi"]), (["en", "hi", "mr"], "flux-general-multi-v1.5", ["en", "hi", "mr"])])
async def test_each_set_of_languages_has_its_listener(deepgram, languages, model, hints):
    ears = DeepgramEars("k", f"{deepgram.address}/v2/listen/a", [], languages)
    await ears.open()
    asked = deepgram.asked[0][1]
    assert asked["model"] == model and asked.get("language_hint") == hints and asked["mip_opt_out"] == "true"
    await ears.close()


async def test_the_voice_follows_the_language_and_the_speed_of_the_caller(deepgram):
    voice, got = DeepgramVoice("k", f"{deepgram.address}/v2/speak"), []
    await voice.open()

    async def pump():
        async for sound in voice.sounds():
            got.append(sound)
    pumping = asyncio.create_task(pump())
    await voice.tune("hi", 1.4)
    await voice.say("नमस्ते")
    await voice.finish()
    async with asyncio.timeout(5):
        while not (got and isinstance(got[-1], Finished)):
            await asyncio.sleep(0.01)
    assert [a[1]["model"] for a in deepgram.asked] == ["flux-priya-en", "flux-shreya-hi"] and voice._speed == 1.15 and not pumping.done()
    await voice.tune("hi", 1.15)
    assert len(deepgram.asked) == 2  # nothing to change
    pumping.cancel()
    await voice.close()


async def test_sound_without_words_says_nothing(deepgram):
    ears = DeepgramEars("k", f"{deepgram.address}/v2/listen/noise")
    await ears.open()
    await talk(ears, 3)
    with pytest.raises(TimeoutError):
        async with asyncio.timeout(0.3):
            async for h in ears.words():
                pytest.fail(f"heard {h}")
    await ears.close()


@pytest.mark.parametrize("make", [lambda a: DeepgramEars("a-key", f"{a}/v2/listen/x"), lambda a: DeepgramVoice("a-key", f"{a}/v2/speak")])
async def test_a_refusal_is_reported_once_and_never_shows_the_key(deepgram, make, caplog):
    deepgram.refuse_with = 402
    with pytest.raises(SpeechDown) as e:
        await make(deepgram.address).open()
    assert e.value.status == 402 and "a-key" not in caplog.text + str(e.value)
    with pytest.raises(SpeechDown) as e:
        await make("ws://127.0.0.1:9").open()
    assert e.value.status == 0


async def collect(voice, into, until=Finished):
    async for sound in voice.sounds():
        into.append(sound)
        if isinstance(sound, until):
            return


async def test_a_reply_is_spoken_as_one_turn(deepgram):
    voice, got = DeepgramVoice("k", f"{deepgram.address}/v2/speak"), []
    await voice.open()
    for text in ("Sure.", "What day?"):
        await voice.say(text)
    await voice.finish()
    await collect(voice, got)
    assert deepgram.said == ["Sure.", "What day?"] and sum(isinstance(g, Finished) for g in got) == 1
    assert sum(len(g) for g in got if isinstance(g, bytes)) == len(practice.tone("Sure. ") + practice.tone("What day? "))
    assert deepgram.asked[0][1] == {"model": "flux-priya-en", "encoding": "linear16", "sample_rate": "24000", "mip_opt_out": "true"}
    await voice.close()


async def enough(got, since, ms):
    """Waits until this much sound has come, however busy the computer is."""
    async with asyncio.timeout(5):
        while sum(len(s) for s in got[since:] if isinstance(s, bytes)) < ms * VOICE_MS:
            await asyncio.sleep(0.002)


async def test_after_a_stop_only_the_words_played_are_reported_and_no_old_sound_follows(deepgram):
    voice, got = DeepgramVoice("k", f"{deepgram.address}/v2/speak"), []
    await voice.open()
    reading = asyncio.create_task(collect(voice, got, type(None)))
    await voice.say("We open at ten and we close at eight every day of the week except Monday")
    await enough(got, 0, 1100)
    assert await voice.stop(1100) == "We open at ten"
    count = len(got)
    await asyncio.sleep(0.05)
    assert len(got) == count
    await voice.say("Closed on Mondays then")
    await enough(got, count, 700)
    assert await voice.stop(700) == "Closed on"  # counted from the start of the call, not of the reply
    reading.cancel()
    await voice.close()


async def test_a_stop_deepgram_cannot_place_starts_a_clean_line(deepgram):
    voice, got = DeepgramVoice("k", f"{deepgram.address}/v2/speak"), []
    await voice.open()
    reading = asyncio.create_task(collect(voice, got))
    await voice.say("Never heard, because no sound was made yet.")
    assert await voice.stop(0) is None
    await voice.say("Hello.")
    await voice.finish()
    await asyncio.wait_for(reading, 2)
    assert len(deepgram.asked) == 2 and isinstance(got[-1], Finished)
    await voice.close()


async def test_a_stop_after_all_the_sound_was_made_asks_deepgram_nothing(deepgram):
    voice, got = DeepgramVoice("k", f"{deepgram.address}/v2/speak"), []
    await voice.open()
    await voice.say("We open at ten.")
    await voice.finish()
    await collect(voice, got)
    assert await voice.stop(300) is None and len(deepgram.asked) == 1 and not deepgram.interrupts
    before = len(got)
    reading = asyncio.create_task(collect(voice, got, type(None)))
    await voice.say("We close at eight every day of the week except Monday")
    await enough(got, before, 700)
    assert await voice.stop(700) == "We close"  # the first reply counts in full, because Deepgram made all of it
    reading.cancel()
    await voice.close()


async def test_a_dropped_line_is_not_silent(deepgram):
    ears, voice = DeepgramEars("k", f"{deepgram.address}/v2/listen/x"), DeepgramVoice("k", f"{deepgram.address}/v2/speak")
    await ears.open()
    await voice.open()
    for line in list(deepgram.lines_open):
        await line.close(1011)
    with pytest.raises(SpeechDown):
        async for _ in ears.words():
            pass
    with pytest.raises(SpeechDown):
        async for _ in voice.sounds():
            pass
    await ears.close()
    await voice.close()


def test_the_addresses_are_deepgrams_and_encrypted():
    import inspect
    assert speech.PLACES == {"india": "wss://api.in.deepgram.com", "us": "wss://api.deepgram.com"}  # both in Deepgram's own list of addresses
    assert "retry" not in inspect.getsource(speech)


def test_the_place_is_one_setting_and_can_only_be_deepgrams(monkeypatch):
    from pydantic import ValidationError

    from app.settings import Settings
    assert Settings(_env_file=None).deepgram_place == "india"
    monkeypatch.setenv("DEEPGRAM_PLACE", "US")
    assert Settings(_env_file=None).deepgram_place == "us"
    monkeypatch.setenv("DEEPGRAM_PLACE", "evil.example")
    with pytest.raises(ValidationError, match="DEEPGRAM_PLACE"):
        Settings(_env_file=None)


def test_the_browser_and_the_server_count_heard_words_alike():
    """The same sentence and time are in web/tests/call.test.ts."""
    assert words_played("We are open from ten until eight.", 1000) == "We are open"
