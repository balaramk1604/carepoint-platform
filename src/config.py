import os
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_config():
    cfg = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
    local = ROOT / "config" / "local.yaml"
    if local.exists():
        override = yaml.safe_load(local.read_text(encoding="utf-8")) or {}
        for section, values in override.items():
            cfg.setdefault(section, {}).update(values)
    cfg["mysql"]["database"] = os.getenv("CP_DB", cfg["mysql"]["database"])
    cfg["mysql"]["password"] = os.getenv("CP_DB_PASSWORD", cfg["mysql"]["password"])
    return cfg


CFG = load_config()
RAW = ROOT / CFG["paths"]["raw"]
OUT = ROOT / CFG["paths"]["outputs"]
