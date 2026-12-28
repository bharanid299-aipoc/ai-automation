import json
import os
import subprocess
import sys

def stitch(job_dir):
    with open(os.path.join(job_dir, "script.json"), "r", encoding="utf-8") as f:
        script = json.load(f)

    clips_dir = os.path.join(job_dir, "clips")
    clip_files = []
    for clip in sorted(script["clips"], key=lambda c: int(c["clip_index"])):
        idx = int(clip["clip_index"])
        path = os.path.abspath(os.path.join(clips_dir, f"clip_{idx:02d}.mp4"))
        if not os.path.exists(path):
            sys.exit(f"Missing clip file: {path}")
        clip_files.append(path)

    list_file = os.path.join(clips_dir, "concat.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for p in clip_files:
            f.write(f"file '{p}'\n")

    raw_out = os.path.join(clips_dir, "merged_raw.mp4")
    final_out = os.path.join(clips_dir, "final.mp4")

    subprocess.check_call([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", list_file,
        "-c", "copy",
        raw_out,
    ])

    last_hint = script["clips"][-1].get("transition_hint", "")
    if last_hint == "fade_to_black":
        dur = float(subprocess.check_output([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            raw_out,
        ], text=True).strip())
        fade_start = max(0.0, dur - 1.0)
        subprocess.check_call([
            "ffmpeg", "-y", "-i", raw_out,
            "-vf", f"fade=t=out:st={fade_start:.2f}:d=1.0",
            "-af", f"afade=t=out:st={fade_start:.2f}:d=1.0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-movflags", "+faststart", "-c:a", "aac", "-b:a", "128k",
            final_out,
        ])
    else:
        os.replace(raw_out, final_out)

    print(f"[STITCH] Final video ready: {final_out}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 pipeline/stitch.py <job_dir>")
    stitch(sys.argv[1])
