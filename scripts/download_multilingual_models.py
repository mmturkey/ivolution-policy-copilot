"""Explicit public-weight download; never reads project documents or benchmarks."""
import argparse
import json
import os
from pathlib import Path


MODELS = ("BAAI/bge-m3", "BAAI/bge-reranker-v2-m3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--model", action="append", choices=MODELS)
    parser.add_argument("--cache-dir", type=Path, default=Path(__file__).resolve().parents[1] / "models" / "multilingual-cache")
    args = parser.parse_args()
    models = args.model or MODELS
    if not args.download:
        print(json.dumps({"models": list(models), "approximate_weight_gb_each": 2.27,
                          "new_packages_required": False, "download_started": False}))
        return
    os.environ.pop("HF_HUB_OFFLINE", None)
    os.environ.pop("TRANSFORMERS_OFFLINE", None)
    os.environ.setdefault("HF_XET_CACHE", str(args.cache_dir.parent / "multilingual-xet"))
    from huggingface_hub import snapshot_download
    from huggingface_hub.utils import disable_progress_bars
    disable_progress_bars()
    for model in models:
        print(json.dumps({"model": model, "status": "downloading_public_weights"}), flush=True)
        try:
            snapshot = Path(snapshot_download(model, cache_dir=args.cache_dir,
                allow_patterns=["*.json", "*.model", "model.safetensors", "pytorch_model.bin"],
                ignore_patterns=["onnx/*", "openvino/*"], max_workers=2))
            if not any((snapshot / name).is_file() and (snapshot / name).stat().st_size > 0
                       for name in ("model.safetensors", "pytorch_model.bin")):
                raise RuntimeError("incomplete_model_snapshot")
        except Exception as exc:
            print(json.dumps({"model": model, "status": "download_failed", "error_type": type(exc).__name__}))
            raise SystemExit(2) from None
        print(json.dumps({"model": model, "status": "downloaded"}), flush=True)


if __name__ == "__main__":
    main()
