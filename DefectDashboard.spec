# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 빌드 스펙 — Windows에서 실행:
#   pyinstaller DefectDashboard.spec
# 결과물: dist/DefectDashboard/DefectDashboard.exe (+ 같은 폴더의 config.json)

from PyInstaller.utils.hooks import collect_all

datas = [
    ("config.json", "."),
    ("assets", "assets"),
    ("sample_data", "sample_data"),
]
binaries = []
hiddenimports = ["waitress"]

# dash/plotly는 JS 번들과 메타데이터를 데이터 파일로 들고 다니므로 전부 수집한다.
for pkg in ("dash", "plotly", "dash_table", "dash_core_components", "dash_html_components"):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass  # 구버전/신버전에 따라 없는 패키지는 건너뛴다

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "IPython", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DefectDashboard",
    debug=False,
    strip=False,
    upx=False,
    console=True,  # 콘솔 창에 로딩 상태/오류를 표시 (숨기려면 False)
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="DefectDashboard",
)
