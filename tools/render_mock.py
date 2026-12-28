"""Offline build using the same Piper models and encoder as render_listening."""
from render_listening import *

if __name__ == "__main__":
    directory = Path(sys.argv[1])
    voices = {name: PiperVoice.load(directory / f"{name}.onnx") for name in ("lj", "alba", "north")}
    blocks = (CONTENT / "ielts_v1/mock_audio.txt").read_text(encoding="utf8").strip().split("\n\n")
    timings = dict(render(block, voices) for block in blocks)
    (CONTENT / "ielts_v1/mock_times.json").write_text(json.dumps(timings, indent=2), encoding="utf8")
