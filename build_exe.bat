@echo off
chcp 65001 > nul
rem ============================================================
rem  코팅 후 디펙 모니터링 대시보드 - Windows exe 빌드 스크립트
rem  사용법: 이 저장소를 받은 Windows PC에서 build_exe.bat 더블클릭
rem  결과물: dist\DefectDashboard\DefectDashboard.exe
rem ============================================================

cd /d "%~dp0"

where python > nul 2>&1
if errorlevel 1 (
    echo [오류] python을 찾을 수 없습니다. Python 3.10+ 설치 후 다시 실행하세요.
    pause
    exit /b 1
)

echo [1/4] 가상환경 생성...
if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate.bat

echo [2/4] 패키지 설치...
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo [오류] 패키지 설치에 실패했습니다. 사내 프록시 환경이면 pip 프록시 설정을 확인하세요.
    pause
    exit /b 1
)

echo [3/4] 샘플 데이터 생성(데모용)...
python tools\generate_sample_data.py

echo [4/4] PyInstaller 빌드...
pyinstaller --noconfirm DefectDashboard.spec
if errorlevel 1 (
    echo [오류] 빌드에 실패했습니다.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  빌드 완료!
echo  실행 파일: dist\DefectDashboard\DefectDashboard.exe
echo  배포 방법: dist\DefectDashboard 폴더 전체를 압축해서 전달
echo  데이터 경로 변경: exe 옆의 config.json 에서 data_dir 수정
echo ============================================================
pause
