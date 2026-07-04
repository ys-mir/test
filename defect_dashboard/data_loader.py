"""회사 서버 raw 데이터 로딩/정규화.

지정된 폴더(네트워크 드라이브 가능)에서 CSV/Excel 파일을 모두 읽어
표준 컬럼명(datetime, lot_id, mask_id, eqp_id, resist, defect_type, defect_count)
으로 정규화한 DataFrame을 만든다. 컬럼 매핑은 config.json의 "columns"에서 바꾼다.
"""

import glob
import logging
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

# 한글 Windows 서버 파일은 cp949인 경우가 많아 순서대로 시도한다.
_ENCODING_CANDIDATES = ("utf-8-sig", "cp949", "utf-8", "latin1")

STANDARD_COLUMNS = [
    "datetime",
    "lot_id",
    "mask_id",
    "eqp_id",
    "resist",
    "defect_type",
    "defect_count",
]


def _read_one(path: Path, encoding: str) -> pd.DataFrame:
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path)
    if encoding != "auto":
        return pd.read_csv(path, encoding=encoding)
    last_err = None
    for enc in _ENCODING_CANDIDATES:
        try:
            return pd.read_csv(path, encoding=enc)
        except (UnicodeDecodeError, UnicodeError) as e:
            last_err = e
    raise last_err


def _find_files(cfg: dict) -> list[Path]:
    data_dir = Path(cfg["_data_dir_resolved"])
    pattern = cfg.get("file_pattern", "*.csv")
    if not data_dir.exists():
        log.warning("데이터 폴더를 찾을 수 없습니다: %s", data_dir)
        return []
    if cfg.get("recursive", True):
        files = glob.glob(str(data_dir / "**" / pattern), recursive=True)
    else:
        files = glob.glob(str(data_dir / pattern))
    # Excel도 함께 배포되는 경우가 있어 xlsx도 집계 대상에 포함
    if pattern.endswith(".csv"):
        extra = str(data_dir / ("**" if cfg.get("recursive", True) else "") / "*.xlsx")
        files += glob.glob(extra, recursive=cfg.get("recursive", True))
    return sorted(Path(f) for f in set(files))


def _normalize(df: pd.DataFrame, column_map: dict) -> pd.DataFrame:
    # raw 컬럼명은 대소문자/공백 차이를 무시하고 매칭한다.
    lookup = {str(c).strip().lower(): c for c in df.columns}
    rename = {}
    for std_name, raw_name in column_map.items():
        raw_key = str(raw_name).strip().lower()
        if raw_key in lookup:
            rename[lookup[raw_key]] = std_name
    df = df.rename(columns=rename)

    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA
    df = df[STANDARD_COLUMNS].copy()

    df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
    df["defect_count"] = pd.to_numeric(df["defect_count"], errors="coerce")
    for col in ("lot_id", "mask_id", "eqp_id", "resist", "defect_type"):
        df[col] = df[col].astype("string").str.strip().fillna("(미지정)")

    df = df.dropna(subset=["datetime", "defect_count"])
    df["date"] = df["datetime"].dt.normalize()
    return df


def load_data(cfg: dict) -> tuple[pd.DataFrame, dict]:
    """모든 raw 파일을 읽어 하나의 DataFrame으로 합친다.

    반환: (정규화된 DataFrame, 로딩 상태 요약 dict)
    """
    files = _find_files(cfg)
    frames = []
    errors = []
    for path in files:
        try:
            raw = _read_one(path, cfg.get("encoding", "auto"))
            frames.append(_normalize(raw, cfg["columns"]))
        except Exception as e:  # 파일 하나가 깨져도 전체 로딩은 계속한다.
            errors.append(f"{path.name}: {e}")
            log.warning("파일 로딩 실패 %s: %s", path, e)

    if frames:
        df = pd.concat(frames, ignore_index=True)
        df = df.drop_duplicates().sort_values("datetime").reset_index(drop=True)
    else:
        df = pd.DataFrame(columns=STANDARD_COLUMNS + ["date"])

    status = {
        "n_files": len(files),
        "n_rows": len(df),
        "errors": errors,
        "data_dir": cfg["_data_dir_resolved"],
    }
    return df, status
