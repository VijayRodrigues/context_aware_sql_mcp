"""Safe local Parquet storage for synthetic datasets."""
from pathlib import Path
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone

import pandas as pd


def write_dataset(frames: dict[str, pd.DataFrame], output_dir: str | Path, metadata: dict) -> None:
    output = Path(output_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix="synthetic_", dir=output.parent))
    try:
        for table, frame in frames.items():
            frame.to_parquet(temporary / f"{table}.parquet", index=False)
        metadata = {**metadata, "generation_timestamp": datetime.now(timezone.utc).isoformat()}
        (temporary / "metadata.json").write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")
        if output.exists():
            shutil.rmtree(output)
        os.replace(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def load_dataset(output_dir: str | Path) -> dict[str, pd.DataFrame]:
    return {p.stem: pd.read_parquet(p) for p in Path(output_dir).glob("*.parquet")}


def load_metadata(output_dir: str | Path) -> dict:
    return json.loads((Path(output_dir) / "metadata.json").read_text(encoding="utf-8"))
