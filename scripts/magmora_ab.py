"""Reproduce the Magmora Rhythm numbers and clips on this page.

Needs: Python 3.12, `pip install pedalboard soundfile numpy`, Magmora (github.com/vplsdev/magmora)
and NAMParametric (github.com/vplsdev/namp-player) installed as VST3, and NAM's standard
"Guitar DI.wav" (github.com/sdatkinson/NeuralAmpModelerPlugin, REAPER/).

    python magmora_ab.py --di "Guitar DI.wav" --namp ../models/magmora-rhythm.namp --out ../audio

Null = 10*log10(sum((real - namp)^2) / sum(real^2)) after the first 100 ms; lower is closer.
"""
import argparse
import json
import struct
from pathlib import Path

import numpy as np
import soundfile as sf
from pedalboard import load_plugin

VST3 = Path.home() / "Library/Audio/Plug-Ins/VST3"
# Magmora controls held fixed in the capture (normalized values): Rhythm channel, high input,
# no pedal/EQ/cab/FX/gate, 0 dB output, no transpose, reactive 4x12 load, standard quality.
FIXED = dict(channel=0.0, pre_lead=0.5, post_lead=0.4, input_jack=0.0, pedal=0.0, eq=0.0, fx=0.0,
             gate_db=0.0, output_db=0.75, transpose_st=0.5, input_db=0.5, load=0.0, quality=0.0,
             standby=1.0, power=1.0, routing=0.0)
SETTINGS = {
    "defaults": {},
    "low-gain": {"pre_rhythm": 0.2},
    "crunch-pre08": {"crunch": 1.0, "pre_rhythm": 0.8},
    "worst": {"crunch": 1.0, "bright": 1.0, "pre_rhythm": 1.0},
}
EXTREMES = [{}] + [{k: v} for k in ("pre_rhythm", "low", "mid", "high", "presence", "resonance")
                   for v in (0.0, 1.0)] + [
    {"post_rhythm": 1.0}, {"bright": 1.0}, {"crunch": 1.0}, {"crunch": 1.0, "pre_rhythm": 1.0},
    {"crunch": 1.0, "bright": 1.0, "pre_rhythm": 1.0}]


def namparametric_state(namp: Path, knobs: list[float]) -> bytes:
    """VST3 state for NAMParametric: the model file, no IR, gate and tone stack off, raw output."""
    def pstr(s):
        b = s.encode()
        return struct.pack("<i", len(b)) + b
    k = knobs + [0.5] * (12 - len(knobs))
    base = [0.0, -80.0, 5.0, 5.0, 5.0, 0.0, 0.0, 0.0, 0.0, 0.0, 12.0, 0.0, 0.0]
    comp = (pstr("###NAMParametric###") + pstr("0.8.0") + pstr(str(namp)) + pstr("")
            + struct.pack("<25d", *base, *k) + b"\0" * 4)
    alphabet = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
    v = int.from_bytes(comp, "little")
    b64 = f"{len(comp)}." + "".join(alphabet[(v >> (6 * i)) & 63] for i in range(((len(comp) << 3) + 5) // 6))
    xml = (f'<?xml version="1.0" encoding="UTF-8"?> <VST3PluginState><IComponent>{b64}'
           "</IComponent></VST3PluginState>").encode() + b"\0"
    return b"VC2!" + struct.pack("<i", len(xml) - 1) + xml


def db(v):
    return 10 * np.log10(np.mean(np.square(v, dtype=np.float64)) + 1e-20)


def magmora(**values):
    p = load_plugin(str(VST3 / "Magmora.vst3"))
    for k, v in {**FIXED, **values}.items():
        p.parameters[k].raw_value = v
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--di", required=True)
    ap.add_argument("--namp", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    namp = Path(a.namp).resolve()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    x, sr = sf.read(a.di, dtype="float32")
    st = np.stack([x, x])
    controls = json.loads(namp.read_text())["metadata"]["parametric"]["controls"]
    defaults = {c["id"]: float(c["default"]) for c in controls}

    def render(setting, cab):
        v = {**defaults, **setting}
        real = magmora(amp=1.0, cabinet=1.0 if cab else 0.0, **v)(st, sr, reset=True)[0]
        player = load_plugin(str(VST3 / "NAMParametric.vst3"))
        player.raw_state = namparametric_state(namp, [v[c["id"]] for c in controls])
        model = player(st, sr, reset=True)
        model = magmora(amp=0.0, cabinet=1.0, **v)(model, sr, reset=True)[0] if cab else model[0]
        n = min(len(real), len(model))
        return real[:n], model[:n]

    skip = sr // 10
    table = []
    for s in EXTREMES:
        r, m = render(s, cab=False)
        table.append({"setting": s, "null_db": round(db(r[skip:] - m[skip:]) - db(r[skip:]), 1),
                      "level_db": round(db(m[skip:]) - db(r[skip:]), 2)})
    clips = []
    for slug, s in SETTINGS.items():
        r, m = render(s, cab=True)
        g = 10 ** (-1 / 20) / max(np.abs(r).max(), np.abs(m).max())
        sf.write(out / f"{slug}-A.wav", r * g, sr, subtype="PCM_24")
        sf.write(out / f"{slug}-B.wav", m * g, sr, subtype="PCM_24")
        clips.append({"id": slug, "setting": s, "null_db": round(db(r[skip:] - m[skip:]) - db(r[skip:]), 1),
                      "level_db": round(db(m[skip:]) - db(r[skip:]), 2)})
    print(json.dumps({"extremes_amp_only": table, "clips_with_cab": clips}, indent=1))


if __name__ == "__main__":
    main()
