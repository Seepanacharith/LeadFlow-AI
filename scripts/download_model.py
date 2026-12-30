"""Download the exact CPU model used in the evaluation. Verify before replacing."""

from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256

url = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"
target = Path(__file__).resolve().parents[1] / "weights.gguf"
temp = target.with_suffix(".part")
expected = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
if __name__ == "__main__":
    h = sha256()
    with urlopen(url, timeout=120) as response, temp.open("wb") as f:
        while chunk := response.read(1024 * 1024):
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest() != expected:
        temp.unlink()
        raise SystemExit("The download differs from the evaluated model. Stopping.")
    temp.replace(target)
    print("Verified", target)
