"""데모/테스트용 샘플 raw 데이터 생성.

실제 서버 데이터가 없어도 대시보드를 확인할 수 있도록
sample_data/ 폴더에 월별 CSV 파일을 만든다.

사용법: python tools/generate_sample_data.py
"""

import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

OUT_DIR = Path(__file__).resolve().parent.parent / "sample_data"

COATERS = ["COT-01", "COT-02", "COT-03", "COT-04"]
RESISTS = ["PR-A100", "PR-B200", "PR-C300"]
# (디펙 유형, 발생 가중치, 건당 평균 개수)
DEFECT_TYPES = [
    ("파티클", 0.34, 6.0),
    ("코멧", 0.18, 3.5),
    ("스트리에이션", 0.14, 2.5),
    ("핀홀", 0.12, 2.0),
    ("버블", 0.12, 2.0),
    ("에지비드 불량", 0.10, 1.5),
]
# 장비별 성능 차이(디펙 배율) — COT-03을 문제 장비로 시뮬레이션
EQP_FACTOR = {"COT-01": 0.8, "COT-02": 1.0, "COT-03": 1.9, "COT-04": 1.1}


def generate(days: int = 90, plates_per_day: int = 14, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days)
    lot_seq = 1000

    for d in range(days):
        day = start + timedelta(days=d)
        # 특정 구간에 이상 발생(레지스트 로트 이슈) 시뮬레이션
        day_factor = 1.6 if 55 <= d <= 62 else 1.0
        for _ in range(plates_per_day):
            lot_seq += 1
            eqp = rng.choice(COATERS)
            resist = rng.choice(RESISTS)
            t = day + timedelta(minutes=rng.randint(8 * 60, 22 * 60))
            lot_id = f"M{t:%y%m}-{lot_seq}"
            mask_id = f"MSK{lot_seq:05d}"
            for name, prob, mean_cnt in DEFECT_TYPES:
                if rng.random() < prob:
                    lam = mean_cnt * EQP_FACTOR[eqp] * day_factor
                    cnt = max(1, int(rng.gauss(lam, lam * 0.5)))
                    rows.append({
                        "INSPECT_TIME": t.strftime("%Y-%m-%d %H:%M:%S"),
                        "LOT_ID": lot_id,
                        "MASK_ID": mask_id,
                        "COATER_ID": eqp,
                        "RESIST": resist,
                        "DEFECT_TYPE": name,
                        "DEFECT_COUNT": cnt,
                    })
    return pd.DataFrame(rows)


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    df = generate()
    df["_month"] = pd.to_datetime(df["INSPECT_TIME"]).dt.strftime("%Y%m")
    for month, sub in df.groupby("_month"):
        path = OUT_DIR / f"coat_defect_{month}.csv"
        sub.drop(columns="_month").to_csv(path, index=False, encoding="utf-8-sig")
        print(f"생성: {path}  ({len(sub):,}행)")


if __name__ == "__main__":
    main()
