"""Extract: read raw CSV files as text. Raw files are never modified."""
import hashlib
import pandas as pd
from .config import CFG, RAW


def extract_batch(batch):
    folder = RAW / batch
    if not folder.is_dir():
        raise FileNotFoundError(f"Batch folder not found: {folder}. Run 'python run.py generate' first.")
    frames = {}
    for source, filename in CFG["sources"].items():
        path = folder / filename
        if path.exists():
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
            df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
            df = df.apply(lambda s: s.str.strip())
            df["source_file"] = f"{batch}/{filename}"
            frames[source] = (df, hashlib.sha256(path.read_bytes()).hexdigest())
    if not frames:
        raise FileNotFoundError(f"No source files in {folder}")
    return frames
