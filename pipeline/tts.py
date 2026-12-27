import asyncio
import json
import os
import subprocess
import sys
import edge_tts

VOICE = os.environ.get("TTS_VOICE", "en-US-ChristopherNeural")

def get_duration(mp3_path):
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        mp3_path,
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return round(float(out), 3)

async def generate_all(job_dir):
    script_path = os.path.join(job_dir, "script.json")
    audio_dir = os.path.join(job_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    with open(script_path, "r", encoding="utf-8") as f:
        script = json.load(f)

    durations = {}
    for clip in script["clips"]:
        idx = int(clip["clip_index"])
        out_mp3 = os.path.join(audio_dir, f"clip_{idx:02d}.mp3")
        text = clip["narration_text"].strip()
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(out_mp3)

        audio_dur = get_duration(out_mp3)
        target_dur = max(float(clip.get("duration_seconds", 0)), audio_dur + 0.35)
        durations[str(idx)] = {
            "audio_duration": audio_dur,
            "render_duration": round(target_dur, 3),
        }
        print(f"[TTS] clip_{idx:02d}: audio={audio_dur}s, render={target_dur}s")

    with open(os.path.join(audio_dir, "durations.json"), "w", encoding="utf-8") as f:
        json.dump(durations, f, indent=2)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 pipeline/tts.py <job_dir>")
    asyncio.run(generate_all(sys.argv[1]))
