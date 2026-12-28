"""Offline build only: python tools/render_listening.py PATH_TO_PIPER_VOICES."""
import json
import sys
from pathlib import Path

import lameenc
import numpy as np
from piper_tts import PiperVoice, SynthesisConfig


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "learning/content"
OUTPUT = ROOT / "static/listening"
RATE = 22050


def silence(seconds):
    return bytes(round(RATE * seconds) * 2)


def render(block, voices):
    header, *lines = block.splitlines()
    level, slug, *_ = header[1:].split("|")
    speed = {"A1": 1.24, "A2": 1.14, "B1": 1.08, "B2": 1.03, "C1": 1, "C2": 1}[level]
    config = SynthesisConfig(length_scale=speed, volume=0.85)
    pcm = bytearray()
    starts = []
    for line in lines:
        voice, _, text = line.split("|")
        starts.append(round(len(pcm) / (RATE * 2), 3))
        if voice == "pause":
            pcm.extend(silence(int(_)))
            continue
        pcm.extend(silence(0.15))
        for chunk in voices[voice].synthesize(text, syn_config=config):
            assert chunk.sample_rate == RATE and chunk.sample_channels == 1
            assert np.max(np.abs(chunk.audio_float_array)) > 0.05
            pcm.extend(chunk.audio_int16_bytes)
            pcm.extend(silence(0.19))
        pcm.extend(silence(0.7 if level == "A1" else 0.22))
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(64)
    encoder.set_in_sample_rate(RATE)
    encoder.set_channels(1)
    encoder.set_quality(2)
    audio = encoder.encode(bytes(pcm)) + encoder.flush()
    (OUTPUT / f"{slug}.mp3").write_bytes(audio)
    seconds = round(len(pcm) / (2 * RATE))
    print(slug, seconds, len(audio), flush=True)
    return slug, {"starts": starts, "seconds": seconds}


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    voices = {name: PiperVoice.load(directory / f"{name}.onnx") for name in ("lj", "alba", "north")}
    OUTPUT.mkdir(exist_ok=True)
    blocks = (CONTENT / "listening_v1.txt").read_text(encoding="utf8").strip().split("\n\n")
    timings = dict(render(block, voices) for block in blocks)
    (CONTENT / "listening_times_v1.json").write_text(json.dumps(timings, indent=2), encoding="utf8")
