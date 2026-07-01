from basic_pitch.inference import predict
from basic_pitch import ICASSP_2022_MODEL_PATH
from pathlib import Path


def wav_to_midi(wav_path: Path, out_dir: Path) -> Path:
    """Basic Pitch で wav → MIDI に変換する"""
    out_dir.mkdir(parents=True, exist_ok=True)

    _, midi_data, _ = predict(
        str(wav_path),
        ICASSP_2022_MODEL_PATH,
        onset_threshold=0.5,
        frame_threshold=0.3,
        minimum_note_length=58,
        melodia_trick=True,
    )

    midi_path = out_dir / f"{wav_path.stem}.mid"
    midi_data.write(str(midi_path))
    return midi_path
