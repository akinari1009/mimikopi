import subprocess
import sys
from pathlib import Path

STEMS = ["vocals", "drums", "bass", "other", "guitar", "piano"]


def separate_stems(input_path: Path, out_dir: Path) -> dict[str, Path]:
    """htdemucs_6s で 6 パートに分離する"""
    cmd = [
        sys.executable, "-m", "demucs",
        "-n", "htdemucs_6s",
        "-o", str(out_dir),
        str(input_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("[demucs stdout]", result.stdout)
        print("[demucs stderr]", result.stderr)
        raise RuntimeError(f"demucs failed:\n{result.stderr}")

    stem_dir = out_dir / "htdemucs_6s" / input_path.stem
    result = {}
    for stem in STEMS:
        wav = stem_dir / f"{stem}.wav"
        if wav.exists():
            result[stem] = wav
        else:
            print(f"[warn] {stem}.wav not found in {stem_dir}")

    return result
