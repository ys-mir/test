"""config.json 로딩.

exe로 배포했을 때는 exe 파일 옆의 config.json을 읽어서
사용자가 데이터 경로(회사 서버 공유 폴더 등)를 코드 수정 없이 바꿀 수 있게 한다.
"""

import json
import shutil
import sys
from pathlib import Path

DEFAULT_CONFIG = {
    "data_dir": "sample_data",
    "file_pattern": "*.csv",
    "recursive": True,
    "encoding": "auto",
    "columns": {
        "datetime": "INSPECT_TIME",
        "lot_id": "LOT_ID",
        "mask_id": "MASK_ID",
        "eqp_id": "COATER_ID",
        "resist": "RESIST",
        "defect_type": "DEFECT_TYPE",
        "defect_count": "DEFECT_COUNT",
    },
    "spec": {"defect_count_usl": 25},
    "server": {"host": "127.0.0.1", "port": 8050, "auto_open_browser": True},
}


def app_base_dir() -> Path:
    """실행 기준 디렉터리. exe(frozen)면 exe 위치, 아니면 프로젝트 루트."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def bundle_dir() -> Path:
    """PyInstaller가 리소스를 풀어놓는 위치(_MEIPASS). 개발 중엔 프로젝트 루트."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", app_base_dir()))
    return app_base_dir()


def load_config() -> dict:
    """exe/프로젝트 옆의 config.json을 읽는다. 없으면 번들 기본값을 복사해 준다."""
    cfg_path = app_base_dir() / "config.json"
    if not cfg_path.exists():
        bundled = bundle_dir() / "config.json"
        if bundled.exists() and bundled != cfg_path:
            try:
                shutil.copy(bundled, cfg_path)
            except OSError:
                cfg_path = bundled
        else:
            cfg_path = bundled

    cfg = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
    if cfg_path.exists():
        with open(cfg_path, "r", encoding="utf-8") as f:
            user_cfg = json.load(f)
        _deep_update(cfg, user_cfg)

    cfg["_config_path"] = str(cfg_path)
    cfg["_data_dir_resolved"] = str(resolve_data_dir(cfg))
    return cfg


def resolve_data_dir(cfg: dict) -> Path:
    """data_dir이 상대 경로면 실행 위치 기준으로 해석한다(UNC 경로는 그대로)."""
    raw = str(cfg.get("data_dir", "sample_data"))
    p = Path(raw)
    if not p.is_absolute() and not raw.startswith("\\\\"):
        p = app_base_dir() / p
        if not p.exists():
            alt = bundle_dir() / raw
            if alt.exists():
                p = alt
    return p


def _deep_update(base: dict, extra: dict) -> None:
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
