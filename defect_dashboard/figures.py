"""Plotly 차트 생성. 색상은 검증된 팔레트(라이트 모드)만 사용한다."""

import pandas as pd
import plotly.graph_objects as go

# 검증 완료 팔레트 (validate_palette.js PASS)
C_BLUE = "#2a78d6"      # 주 시리즈
C_CRITICAL = "#d03b3b"  # USL(스펙 상한) 표시
INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SURFACE = "#fcfcfb"

# 히트맵용 순차(단일 색상) 램프 — blue 100→700
SEQ_BLUE = [
    [0.0, "#cde2fb"], [0.17, "#9ec5f4"], [0.33, "#6da7ec"],
    [0.5, "#3987e5"], [0.67, "#256abf"], [0.83, "#184f95"], [1.0, "#0d366b"],
]

_FONT = 'system-ui, -apple-system, "Segoe UI", "Malgun Gothic", sans-serif'


def _base_layout(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        title={"text": title, "font": {"size": 15, "color": INK}, "x": 0.02},
        font={"family": _FONT, "size": 12, "color": INK_2},
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        margin={"l": 56, "r": 24, "t": 48, "b": 44},
        hoverlabel={"bgcolor": "#ffffff", "font": {"family": _FONT, "color": INK}},
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=GRID, linecolor=AXIS, tickcolor=AXIS, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, linecolor=AXIS, tickcolor=AXIS, zeroline=False)
    return fig


def empty_figure(message: str = "표시할 데이터가 없습니다") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font={"color": MUTED, "size": 14})
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base_layout(fig, "")


def daily_trend(df: pd.DataFrame, usl: float | None) -> go.Figure:
    """일별 매당 평균 디펙 수 트렌드 + UCL(평균+3σ)/USL 기준선."""
    if df.empty:
        return empty_figure()
    daily = df.groupby("date")["defect_count"].mean().reset_index()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["defect_count"],
        mode="lines+markers", name="평균 디펙/매",
        line={"color": C_BLUE, "width": 2}, marker={"size": 8, "color": C_BLUE},
        hovertemplate="%{x|%Y-%m-%d}<br>평균 디펙 %{y:.1f}개/매<extra></extra>",
    ))

    mean = daily["defect_count"].mean()
    ucl = mean + 3 * daily["defect_count"].std(ddof=0)
    fig.add_hline(y=ucl, line={"color": INK_2, "width": 1, "dash": "dot"},
                  annotation_text=f"UCL {ucl:.1f}", annotation_font_color=INK_2)
    if usl is not None:
        fig.add_hline(y=usl, line={"color": C_CRITICAL, "width": 1, "dash": "dash"},
                      annotation_text=f"USL {usl:g}", annotation_font_color=C_CRITICAL)

    fig = _base_layout(fig, "일별 평균 디펙 트렌드 (개/매)")
    fig.update_xaxes(title=None)
    fig.update_yaxes(rangemode="tozero", title=None)
    fig.update_layout(hovermode="x unified")
    return fig


def defect_pareto(df: pd.DataFrame) -> go.Figure:
    """디펙 유형별 파레토(내림차순 가로 막대, 점유율 직접 라벨)."""
    if df.empty:
        return empty_figure()
    by_type = (df.groupby("defect_type")["defect_count"].sum()
               .sort_values(ascending=True))
    total = by_type.sum() or 1
    labels = [f" {v:,.0f} ({v / total * 100:.0f}%)" for v in by_type.values]

    fig = go.Figure(go.Bar(
        x=by_type.values, y=by_type.index, orientation="h",
        marker={"color": C_BLUE, "cornerradius": 4},
        width=0.55,
        text=labels, textposition="outside", textfont={"color": INK_2},
        hovertemplate="%{y}<br>디펙 %{x:,}개<extra></extra>",
    ))
    fig = _base_layout(fig, "디펙 유형별 파레토")
    fig.update_xaxes(title=None, range=[0, float(by_type.max()) * 1.25])
    fig.update_yaxes(title=None, showgrid=False)
    return fig


def eqp_box(df: pd.DataFrame, usl: float | None) -> go.Figure:
    """코터 장비별 매당 디펙 수 분포(박스 플롯)."""
    if df.empty:
        return empty_figure()
    fig = go.Figure()
    for eqp in sorted(df["eqp_id"].unique()):
        sub = df.loc[df["eqp_id"] == eqp, "defect_count"]
        fig.add_trace(go.Box(
            y=sub, name=eqp, boxpoints="outliers",
            line={"color": C_BLUE, "width": 2},
            fillcolor="rgba(42,120,214,0.15)",
            marker={"color": C_BLUE, "size": 5},
            hovertemplate=f"{eqp}<br>디펙 %{{y}}개<extra></extra>",
        ))
    if usl is not None:
        fig.add_hline(y=usl, line={"color": C_CRITICAL, "width": 1, "dash": "dash"},
                      annotation_text=f"USL {usl:g}", annotation_font_color=C_CRITICAL)
    fig = _base_layout(fig, "코터 장비별 디펙 분포 (개/매)")
    fig.update_yaxes(rangemode="tozero", title=None)
    return fig


def eqp_type_heatmap(df: pd.DataFrame) -> go.Figure:
    """장비 × 디펙 유형 히트맵(합계, 순차 blue 램프)."""
    if df.empty:
        return empty_figure()
    pivot = df.pivot_table(index="eqp_id", columns="defect_type",
                           values="defect_count", aggfunc="sum", fill_value=0)
    fig = go.Figure(go.Heatmap(
        z=pivot.values, x=list(pivot.columns), y=list(pivot.index),
        colorscale=SEQ_BLUE, xgap=2, ygap=2,
        colorbar={"thickness": 12, "outlinewidth": 0, "tickfont": {"color": INK_2}},
        hovertemplate="%{y} · %{x}<br>디펙 %{z:,}개<extra></extra>",
    ))
    fig = _base_layout(fig, "장비 × 디펙 유형 히트맵 (합계)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig
