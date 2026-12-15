"""Fetch pinned public model snapshots during the Docker build."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from urllib.request import urlretrieve

MODELS = {
    "mini": ("sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
             ["tokenizer.json", "onnx/model_quint8_avx2.onnx"]),
    "t5": ("Xenova/flan-t5-small", "311454e83bc784267fd7eef5940ee854144abbec",
           ["tokenizer.json", "onnx/encoder_model_quantized.onnx", "onnx/decoder_model_quantized.onnx"]),
    "speech": ("Systran/faster-whisper-tiny.en", "0d3d19a32d3338f10357c0889762bd8d64bbdeba",
               ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]),
}


def fetch(item):
    name, (repo, rev, files) = item
    folder = Path("weights", name)
    folder.mkdir(parents=True, exist_ok=True)
    for file in files:
        target = folder / Path(file).name
        if target.exists():
            continue
        print("Fetching", name, file, flush=True)
        for attempt in range(4):
            try:
                tmp = target.with_suffix(".part")
                urlretrieve(f"https://huggingface.co/{repo}/resolve/{rev}/{file}?download=true", tmp)
                tmp.replace(target)
                break
            except OSError:
                if attempt == 3:
                    raise
                sleep(2 ** attempt)


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(fetch, MODELS.items()))
    import hashlib
    import json
    for path, expected in json.loads(Path("weights.json").read_text()).items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Unexpected model checksum for {path}")
