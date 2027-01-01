import hashlib
import importlib.metadata as metadata
import json
import os
import platform
import random
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import SEED


def set_global_seed(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)


def to_native(value):
    if isinstance(value, dict):
        return {str(k): to_native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_native(v) for v in value]
    if isinstance(value, np.ndarray):
        return [to_native(v) for v in value.tolist()]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if np.isnan(value) else float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (pd.Timestamp,)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, float) and (np.isnan(value) or np.isinf(value)):
        return None
    return value


def save_json(data, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(to_native(data), handle, ensure_ascii=False, indent=2)


def load_json(path: Path, obrigatorio: bool = True):
    path = Path(path)
    if not path.is_file():
        if obrigatorio:
            raise FileNotFoundError(f"Ficheiro JSON não encontrado: {path}")
        return {}
    try:
        with path.open("r", encoding="utf-8-sig") as handle:
            return json.load(handle)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON inválido em {path}: {exc}") from exc


def load_csv_seguro(path: Path, obrigatorio: bool = True, colunas_esperadas=None, **kwargs) -> pd.DataFrame:
    path = Path(path)
    if not path.is_file():
        if obrigatorio:
            raise FileNotFoundError(f"Ficheiro CSV não encontrado: {path}")
        return pd.DataFrame(columns=list(colunas_esperadas or []))
    try:
        df = pd.read_csv(path, encoding="utf-8-sig", **kwargs)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=list(colunas_esperadas or []))
    if colunas_esperadas:
        faltantes = [c for c in colunas_esperadas if c not in df.columns]
        if faltantes:
            raise ValueError(f"Colunas em falta em {path}: {faltantes}")
    return df


def fmt_num(value, decimals: int = 2) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "n/d"
    formatted = f"{float(value):,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(value, decimals: int = 2) -> str:
    return f"{fmt_num(value, decimals)}%"


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def environment_info() -> dict:
    packages = [
        "numpy", "pandas", "scipy", "scikit-learn", "matplotlib", "joblib",
        "reportlab", "streamlit", "python-pptx", "nbformat", "nbclient",
    ]
    versions = {}
    for name in packages:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    info = {
        "python": platform.python_version(),
        "sistema_operativo": platform.platform(),
        "cpu_logicos": os.cpu_count(),
        "pacotes": versions,
        "semente_aleatoria": SEED,
    }
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / (1024 ** 3), 2)
    except Exception:
        info["ram_gb"] = None
    return info
