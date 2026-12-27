import importlib.util
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath("."))

WIDTH = 1280
HEIGHT = 720
FPS = 24

def render_clip(job_dir, clip_index):
    scene_path = os.path.join(job_dir, "scenes", f"clip_{clip_index:02d}.py")
    audio_path = os.path.join(job_dir, "audio", f"clip_{clip_index:02d}.mp3")
    clips_dir = os.path.join(job_dir, "clips")
    os.makedirs(clips_dir, exist_ok=True)
    out_mp4 = os.path.join(clips_dir, f"clip_{clip_index:02d}.mp4")

    with open(os.path.join(job_dir, "audio", "durations.json"), "r", encoding="utf-8") as f:
        durations = json.load(f)
    duration = float(durations[str(clip_index)]["render_duration"])
    total_frames = max(1, int(round(duration * FPS)))

    spec = importlib.util.spec_from_file_location(f"clip_{clip_index:02d}", scene_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-t", f"{duration:.3f}",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame_idx in range(total_frames):
        t = frame_idx / FPS
        img = mod.render_frame(t, duration, WIDTH, HEIGHT)
        if img.size != (WIDTH, HEIGHT):
            img = img.resize((WIDTH, HEIGHT))
        if img.mode != "RGB":
            img = img.convert("RGB")
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        sys.exit(f"FFmpeg failed with exit code {ret}")
    print(f"[RENDER] Saved {out_mp4} ({total_frames} frames, {duration}s)")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Usage: python3 pipeline/render_runner.py <job_dir> <clip_index>")
    render_clip(sys.argv[1], int(sys.argv[2]))
