import io
import re
import os
import subprocess
import tempfile
from pathlib import Path

import streamlit as st
from faster_whisper import WhisperModel


@st.cache_resource
def get_whisper():
    return WhisperModel(
        "base",
        device="cpu",
        compute_type="int8",
        cpu_threads=4
    )



def decode_wav(audio_bytes):
    import wave
    import numpy as np

    with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
        channels = wav.getnchannels()
        rate = wav.getframerate()
        width = wav.getsampwidth()
        frames = wav.readframes(wav.getnframes())

    if width == 2:
        audio = np.frombuffer(
            frames, dtype="<i2"
        ).astype(np.float32) / 32768.0

    elif width == 4:
        audio = np.frombuffer(
            frames, dtype="<i4"
        ).astype(np.float32) / 2147483648.0

    elif width == 1:
        audio = (
            np.frombuffer(
                frames, dtype=np.uint8
            ).astype(np.float32) - 128
        ) / 128.0

    else:
        raise ValueError("Unsupported WAV format")

    if channels > 1:
        audio = audio.reshape(
            -1, channels
        ).mean(axis=1)

    if len(audio) == 0:
        raise ValueError("Empty audio recording")

    if rate != 16000:
        length = max(
            1, round(len(audio) * 16000 / rate)
        )

        audio = np.interp(
            np.arange(length) * rate / 16000,
            np.arange(len(audio)),
            audio
        )

    return np.ascontiguousarray(
        audio, dtype=np.float32
    )


def transcribe_audio(audio_bytes):
    import time

    start = time.perf_counter()

    audio = decode_wav(audio_bytes)

    print(
        f"[VOICE] Audio decoded: "
        f"{len(audio) / 16000:.2f} s"
    )

    model = get_whisper()

    segments, info = model.transcribe(
        audio,
        language="pl",
        beam_size=1,
        vad_filter=False
    )

    text = " ".join(
        segment.text.strip()
        for segment in segments
    ).strip()

    elapsed = time.perf_counter() - start

    print(f"[VOICE] Recognized: {text}")
    print(f"[VOICE] Time: {elapsed:.2f} s")

    return text


def clean_speech(text):

    text = re.sub(
        r"```.*?```",
        "Kod programu znajduje sie na ekranie.",
        text,
        flags=re.DOTALL
    )

    text = re.sub(
        r"https?://\S+",
        "",
        text
    )

    text = re.sub(
        r"[*#_`]",
        "",
        text
    )

    return text.strip()[:4000]


def synthesize_voice(text):

    text = clean_speech(text)

    if not text:
        raise ValueError("No text to speak")

    with tempfile.TemporaryDirectory() as folder:

        output = Path(folder) / "voice.wav"
        input_file = Path(folder) / "speech.txt"

        input_file.write_text(
            text,
            encoding="utf-8-sig"
        )

        script = """
        Add-Type -AssemblyName System.Speech

        $speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer

        try {
            $voices = @(
                $speaker.GetInstalledVoices() |
                Where-Object {
                    $_.Enabled -and
                    $_.VoiceInfo.Culture.Name -like "pl-*"
                }
            )

            if ($voices.Count -eq 0) {
                throw "No Polish SAPI voice installed"
            }

            $speaker.SelectVoice(
                $voices[0].VoiceInfo.Name
            )

            $speaker.Rate = 0
            $speaker.Volume = 100

            $text = Get-Content `
                -LiteralPath $env:JARVIS_SPEECH_TEXT `
                -Raw -Encoding UTF8

            $speaker.SetOutputToWaveFile(
                $env:JARVIS_SPEECH_OUTPUT
            )

            $speaker.Speak($text)

        } finally {
            $speaker.Dispose()
        }
        """

        env = os.environ.copy()

        env["JARVIS_SPEECH_TEXT"] = str(input_file)
        env["JARVIS_SPEECH_OUTPUT"] = str(output)

        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                script
            ],
            env=env,
            capture_output=True,
            timeout=180
        )

        if result.returncode != 0 or not output.exists():
            error = result.stderr.decode(
                errors="replace"
            )
            raise RuntimeError(
                error or "Speech synthesis failed"
            )

        return output.read_bytes()



# JARVIS_PIPER_V073

import wave
import time
import threading

try:
    from piper_tts import PiperVoice
except ImportError:
    from piper import PiperVoice

PIPER_MODEL = (
    Path(__file__).resolve().parent
    / "voices"
    / "pl_PL-darkman-medium.onnx"
)

_piper_lock = threading.Lock()
_windows_voice = synthesize_voice


@st.cache_resource
def get_piper():
    return PiperVoice.load(
        str(PIPER_MODEL)
    )


def synthesize_voice(text):

    text = clean_speech(text)

    if not text:
        raise ValueError("Empty speech text")

    start = time.perf_counter()

    try:
        model = get_piper()
        buffer = io.BytesIO()

        with _piper_lock:
            with wave.open(buffer, "wb") as wav:
                model.synthesize_wav(text, wav)

        data = buffer.getvalue()

        with wave.open(io.BytesIO(data), "rb") as wav:
            if wav.getnframes() == 0:
                raise RuntimeError("Empty Piper audio")

        print(
            "[PIPER] Speech generated in "
            f"{time.perf_counter()-start:.2f} s"
        )

        return data

    except Exception as error:

        print(f"[PIPER ERROR] {error}")
        print("[VOICE] Using Windows fallback")

        st.warning(
            "Piper unavailable. Using Windows voice."
        )

        return _windows_voice(text)

