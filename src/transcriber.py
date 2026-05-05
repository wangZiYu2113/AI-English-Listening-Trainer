import whisper
import json
import re
import sys
from pathlib import Path


def group_into_sentences(segments: list) -> list:
    """Group word-level segments into sentences by punctuation."""
    sentences = []
    current = []
    start = None

    for seg in segments:
        for word in seg.get("words", []):
            text = word["word"]
            if not text.strip():
                continue
            if start is None:
                start = word["start"]
            current.append(text)
            if re.search(r'[。！？：；.!?:;]\s*$', text):
                sentences.append({
                    "text": "".join(current),
                    "start": round(start, 2),
                    "end": round(word["end"], 2),
                })
                current = []
                start = None

    if current:
        sentences.append({
            "text": "".join(current),
            "start": round(start, 2),
            "end": round(segments[-1]["end"], 2),
        })
    return sentences


def main():
    model_name = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].endswith(".mp3") else "turbo"

    # Collect target files
    downloads_dir = Path(__file__).parent.parent / "downloads"
    transcripts_dir = Path(__file__).parent.parent / "transcripts"
    transcripts_dir.mkdir(exist_ok=True)

    audio_ext = (".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg")
    all_files = sorted(f for f in downloads_dir.iterdir()
                       if f.suffix.lower() in audio_ext and f.is_file())

    if not all_files:
        print("No audio files found.")
        return

    # Filter: if last arg looks like a filename filter
    target_filter = None
    for arg in sys.argv[1:]:
        if arg not in ("tiny", "base", "small", "medium", "large", "turbo"):
            target_filter = arg

    if target_filter:
        all_files = [f for f in all_files if target_filter in f.name]

    pending = [f for f in all_files
               if not (transcripts_dir / f"{f.stem}.json").exists()]

    if not pending:
        print(f"All {len(all_files)} file(s) already transcribed, nothing to do.")
        return

    print(f"Loading model: {model_name}")
    model = whisper.load_model(model_name)
    print(f"Found {len(pending)} file(s) to transcribe ({len(all_files) - len(pending)} already done)\n")

    for i, audio_file in enumerate(pending, 1):
        out_path = transcripts_dir / f"{audio_file.stem}.json"
        print(f"[{i}/{len(pending)}] {audio_file.name}")
        try:
            result = model.transcribe(str(audio_file), word_timestamps=True, language="zh")
            data = {
                "file": audio_file.name,
                "text": result["text"].strip(),
                "language": result.get("language", "zh"),
                "sentences": group_into_sentences(result["segments"]),
            }
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"  -> {len(data['sentences'])} sentences, saved")
        except Exception as e:
            print(f"  -> Error: {e}")

    print("\nDone!")


if __name__ == "__main__":
    main()
