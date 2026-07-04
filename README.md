# 코팅 후 디펙 모니터링 대시보드

마스크 포토 공정 코팅 후(post-coat) 디펙 raw 데이터를 회사 서버 폴더에서 읽어
트렌드/파레토/장비별 분포/히트맵으로 보여주는 대시보드입니다.
Windows exe로 빌드해 파이썬이 설치되지 않은 PC에도 배포할 수 있습니다.

## 주요 기능

- **일별 디펙 트렌드**: 매(plate)당 평균 디펙 수 + UCL(평균+3σ)/USL 기준선
- **디펙 유형 파레토**: 파티클/코멧/스트리에이션 등 유형별 점유율
- **코터 장비별 분포**: 장비 간 디펙 수준 비교(박스 플롯)
- **장비 × 디펙 유형 히트맵**: 문제 장비-유형 조합 파악
- **검사 이력 테이블**: USL 초과 건 하이라이트
- 기간 / 장비 / 디펙 유형 / 레지스트 필터, 데이터 새로고침 버튼

## 빠른 시작 (개발 PC)

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python tools/generate_sample_data.py   # 데모용 샘플 데이터 생성
python app.py
```

브라우저가 자동으로 열립니다 (기본 http://127.0.0.1:8050).

## Windows exe 빌드 & 배포

Windows PC에서 `build_exe.bat` 를 더블클릭하면 끝입니다.
(가상환경 생성 → 패키지 설치 → PyInstaller 빌드까지 자동)

- 결과물: `dist\DefectDashboard\DefectDashboard.exe`
- 배포: `dist\DefectDashboard` **폴더 전체**를 압축해서 전달
  (exe 단독 파일이 아니라 폴더째 배포하는 방식이라 실행 속도가 빠르고 백신 오탐이 적습니다)
- 받은 사람은 압축 해제 후 `DefectDashboard.exe` 더블클릭만 하면 됩니다.
  파이썬 설치 불필요.

## 회사 서버 raw 데이터 연결

exe 옆(개발 시엔 프로젝트 루트)의 `config.json` 을 수정합니다.

```json
{
  "data_dir": "\\\\fileserver\\photo\\coat_defect_raw",
  "file_pattern": "*.csv",
  "recursive": true,
  "encoding": "auto",
  "columns": {
    "datetime":     "INSPECT_TIME",
    "lot_id":       "LOT_ID",
    "mask_id":      "MASK_ID",
    "eqp_id":       "COATER_ID",
    "resist":       "RESIST",
    "defect_type":  "DEFECT_TYPE",
    "defect_count": "DEFECT_COUNT"
  },
  "spec": { "defect_count_usl": 25 },
  "server": { "host": "127.0.0.1", "port": 8050, "auto_open_browser": true }
}
```

| 항목 | 설명 |
|---|---|
| `data_dir` | raw 데이터 폴더. 네트워크 경로(UNC, `\\\\서버\\공유폴더`)나 드라이브 문자(`Z:/...`) 모두 가능. JSON이므로 `\`는 `\\`로 두 번 씁니다. |
| `file_pattern` | 읽을 파일 패턴. CSV 외에 같은 폴더의 `*.xlsx`도 자동 포함 |
| `columns` | **오른쪽 값을 실제 raw 파일의 컬럼명으로 수정** — 코드 수정 없이 어떤 컬럼 구성이든 매핑 가능. 대소문자는 구분하지 않습니다. |
| `encoding` | `auto`면 utf-8/cp949(한글 Windows)를 순서대로 시도 |
| `spec.defect_count_usl` | 매당 디펙 수 스펙 상한. 트렌드/박스 차트 기준선과 초과율 KPI에 사용 |

데이터는 화면의 **[데이터 새로고침]** 버튼으로 서버에서 다시 읽어옵니다.

## raw 데이터 형식 (기본 가정)

폴더 안의 CSV/Excel 파일, 1행 = 검사 1건의 디펙 유형별 기록:

```csv
INSPECT_TIME,LOT_ID,MASK_ID,COATER_ID,RESIST,DEFECT_TYPE,DEFECT_COUNT
2026-06-01 09:12:00,M2606-1001,MSK01001,COT-01,PR-A100,파티클,4
2026-06-01 09:12:00,M2606-1001,MSK01001,COT-01,PR-A100,핀홀,1
```

실제 서버 파일의 컬럼명이 다르면 `config.json`의 `columns`만 바꾸면 됩니다.

## 프로젝트 구조

```
app.py                      # 실행 진입점 (서버 기동 + 브라우저 오픈)
defect_dashboard/
  config.py                 # config.json 로딩 (exe 옆 파일 우선)
  data_loader.py            # 서버 폴더 스캔, CSV/Excel 파싱, 컬럼 정규화
  figures.py                # Plotly 차트
  dashboard.py              # Dash 레이아웃/콜백
assets/style.css            # 화면 스타일
tools/generate_sample_data.py  # 데모 데이터 생성
DefectDashboard.spec        # PyInstaller 빌드 스펙
build_exe.bat               # 원클릭 빌드 스크립트 (Windows)
```
