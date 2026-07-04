"""코팅 후 디펙 모니터링 대시보드 실행 진입점.

- 개발:   python app.py
- 배포:   PyInstaller로 만든 DefectDashboard.exe 더블클릭
실행하면 로컬 웹 서버(waitress)를 띄우고 기본 브라우저를 자동으로 연다.
"""

import logging
import socket
import sys
import threading
import webbrowser

from defect_dashboard.config import load_config
from defect_dashboard.dashboard import create_app

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s")
log = logging.getLogger("defect-dashboard")


def _pick_port(host: str, preferred: int) -> int:
    """선호 포트가 사용 중이면(중복 실행 등) 다음 빈 포트를 찾는다."""
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((host, port)) != 0:
                return port
    return preferred


def main() -> None:
    cfg = load_config()
    server_cfg = cfg.get("server", {})
    host = server_cfg.get("host", "127.0.0.1")
    port = _pick_port(host, int(server_cfg.get("port", 8050)))
    url = f"http://{host}:{port}"

    app = create_app(cfg)

    log.info("데이터 폴더: %s", cfg["_data_dir_resolved"])
    log.info("대시보드 시작: %s  (종료: 이 창을 닫거나 Ctrl+C)", url)

    if server_cfg.get("auto_open_browser", True):
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    try:
        from waitress import serve
        serve(app.server, host=host, port=port, threads=8)
    except ImportError:
        app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("실행 중 오류가 발생했습니다.")
        if getattr(sys, "frozen", False):
            input("\n오류 내용을 확인한 뒤 Enter 키를 누르면 종료합니다...")
        raise
