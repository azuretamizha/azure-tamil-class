import subprocess
import time

CMD_TIMEOUT = 300          # seconds; no single ffmpeg/Chrome/dot command may hang the run


def run(cmd, cwd=None, timeout=CMD_TIMEOUT):
    name = str(cmd[0]).rsplit("/", 1)[-1]
    start = time.monotonic()
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"Command timed out after {timeout}s ({name}): "
                           f"{' '.join(map(str, cmd))[:400]}") from e
    took = time.monotonic() - start
    if took > 60:
        print(f"(slow command: {name} took {took:.0f}s)")
    if result.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(map(str, cmd))}\n{result.stderr[-2000:]}")
    return result.stdout


def duration(path, cwd=None):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", str(path)], cwd=cwd, timeout=60)
    return float(out.strip())
