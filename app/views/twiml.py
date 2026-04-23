from twilio.twiml.voice_response import Gather, Pause, VoiceResponse

from app.models.speech import TTSPlayback


def append_playback(target: VoiceResponse | Gather, playback: TTSPlayback) -> None:
    if playback.mode == "play" and playback.audio_url:
        target.play(playback.audio_url)
        return

    say_kwargs: dict[str, str] = {}
    if playback.voice:
        say_kwargs["voice"] = playback.voice
    if playback.language:
        say_kwargs["language"] = playback.language

    target.say(playback.text or "", **say_kwargs)


def build_outbound_greeting_response(
    intro_playback: TTSPlayback,
    first_question_playback: TTSPlayback,
    gather_action_url: str,
) -> str:
    response = VoiceResponse()
    append_playback(response, intro_playback)
    response.append(Pause(length=1))

    gather = Gather(
        input="speech dtmf",
        action=gather_action_url,
        method="POST",
        speech_timeout="auto",
        timeout=3,
        action_on_empty_result=True,
        language=intro_playback.language or first_question_playback.language,
    )
    append_playback(gather, first_question_playback)
    response.append(gather)
    response.redirect(gather_action_url, method="POST")
    return str(response)


def build_followup_response(reply_playback: TTSPlayback, gather_action_url: str) -> str:
    response = VoiceResponse()
    gather = Gather(
        input="speech dtmf",
        action=gather_action_url,
        method="POST",
        speech_timeout="auto",
        timeout=3,
        action_on_empty_result=True,
        language=reply_playback.language,
    )
    append_playback(gather, reply_playback)
    response.append(gather)
    response.redirect(gather_action_url, method="POST")
    return str(response)


def build_no_speech_response(retry_playback: TTSPlayback, gather_action_url: str) -> str:
    response = VoiceResponse()
    gather = Gather(
        input="speech dtmf",
        action=gather_action_url,
        method="POST",
        speech_timeout="auto",
        timeout=3,
        action_on_empty_result=True,
        language=retry_playback.language,
    )
    append_playback(gather, retry_playback)
    response.append(gather)
    response.redirect(gather_action_url, method="POST")
    return str(response)


def build_call_end_response(reply_playback: TTSPlayback) -> str:
    response = VoiceResponse()
    append_playback(response, reply_playback)
    response.hangup()
    return str(response)


def build_human_takeover_response(transfer_to: str) -> str:
    response = VoiceResponse()
    response.say(
        "Okay, one moment. I am connecting you to our team now.",
        voice="alice",
        language="en-IN",
    )
    response.dial(transfer_to)
    return str(response)


def build_browser_takeover_response(client_identity: str) -> str:
    response = VoiceResponse()
    response.say(
        "Okay, one moment. I am connecting you to our team dashboard now.",
        voice="alice",
        language="en-IN",
    )
    dial = response.dial()
    dial.client(client_identity)
    return str(response)
