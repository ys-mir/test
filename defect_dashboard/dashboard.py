"""Dash 앱 구성: 레이아웃 + 콜백."""

import io
from datetime import date, timedelta

import dash
import pandas as pd
from dash import Input, Output, State, dash_table, dcc, html

from . import figures
from .config import bundle_dir
from .data_loader import load_data

INK = "#0b0b0b"
INK_2 = "#52514e"
MUTED = "#898781"
CRITICAL = "#d03b3b"


def _kpi_tile(tile_id: str, label: str) -> html.Div:
    return html.Div(className="kpi-tile", children=[
        html.Div(label, className="kpi-label"),
        html.Div(id=tile_id, className="kpi-value", children="–"),
    ])


def create_app(cfg: dict) -> dash.Dash:
    app = dash.Dash(
        __name__,
        title="코팅 후 디펙 모니터링",
        assets_folder=str(bundle_dir() / "assets"),
    )

    usl = cfg.get("spec", {}).get("defect_count_usl")

    app.layout = html.Div(className="page", children=[
        dcc.Store(id="store-data"),

        html.Div(className="header", children=[
            html.Div(children=[
                html.H1("코팅 후 디펙 모니터링 대시보드"),
                html.Div(id="data-status", className="subtitle"),
            ]),
            html.Button("데이터 새로고침", id="btn-refresh", className="refresh-btn", n_clicks=0),
        ]),

        html.Div(className="filter-row", children=[
            html.Div(className="filter", children=[
                html.Label("기간"),
                dcc.DatePickerRange(id="f-date", display_format="YYYY-MM-DD"),
            ]),
            html.Div(className="filter", children=[
                html.Label("코터 장비"),
                dcc.Dropdown(id="f-eqp", multi=True, placeholder="전체"),
            ]),
            html.Div(className="filter", children=[
                html.Label("디펙 유형"),
                dcc.Dropdown(id="f-type", multi=True, placeholder="전체"),
            ]),
            html.Div(className="filter", children=[
                html.Label("레지스트"),
                dcc.Dropdown(id="f-resist", multi=True, placeholder="전체"),
            ]),
        ]),

        html.Div(className="kpi-row", children=[
            _kpi_tile("kpi-plates", "검사 매수"),
            _kpi_tile("kpi-defects", "총 디펙 수"),
            _kpi_tile("kpi-avg", "평균 디펙 (개/매)"),
            _kpi_tile("kpi-over", "USL 초과율"),
        ]),

        html.Div(className="chart-grid", children=[
            html.Div(className="card wide", children=[dcc.Graph(id="g-trend", config={"displayModeBar": False})]),
            html.Div(className="card", children=[dcc.Graph(id="g-pareto", config={"displayModeBar": False})]),
            html.Div(className="card", children=[dcc.Graph(id="g-box", config={"displayModeBar": False})]),
            html.Div(className="card wide", children=[dcc.Graph(id="g-heatmap", config={"displayModeBar": False})]),
        ]),

        html.Div(className="card table-card", children=[
            html.H2("검사 이력 (최근 200건)"),
            dash_table.DataTable(
                id="tbl-recent",
                columns=[
                    {"name": "검사시각", "id": "datetime"},
                    {"name": "LOT", "id": "lot_id"},
                    {"name": "MASK", "id": "mask_id"},
                    {"name": "코터", "id": "eqp_id"},
                    {"name": "레지스트", "id": "resist"},
                    {"name": "디펙 유형", "id": "defect_type"},
                    {"name": "디펙 수", "id": "defect_count"},
                ],
                page_size=15,
                sort_action="native",
                style_table={"overflowX": "auto"},
                style_cell={
                    "fontFamily": 'system-ui, "Segoe UI", "Malgun Gothic", sans-serif',
                    "fontSize": "13px", "padding": "6px 10px", "color": INK_2,
                    "textAlign": "left",
                },
                style_header={"fontWeight": "600", "color": INK,
                              "backgroundColor": "#f9f9f7",
                              "borderBottom": "1px solid #c3c2b7"},
                style_data={"borderBottom": "1px solid #e1e0d9"},
                style_data_conditional=(
                    [{
                        "if": {"filter_query": f"{{defect_count}} > {usl}",
                               "column_id": "defect_count"},
                        "color": CRITICAL, "fontWeight": "600",
                    }] if usl is not None else []
                ),
            ),
        ]),

        html.Div(className="footer", children=[
            html.Span(f"설정 파일: {cfg.get('_config_path', '')}"),
        ]),
    ])

    @app.callback(
        Output("store-data", "data"),
        Output("data-status", "children"),
        Output("f-eqp", "options"),
        Output("f-type", "options"),
        Output("f-resist", "options"),
        Output("f-date", "min_date_allowed"),
        Output("f-date", "max_date_allowed"),
        Output("f-date", "start_date"),
        Output("f-date", "end_date"),
        Input("btn-refresh", "n_clicks"),
        State("f-date", "start_date"),
        State("f-date", "end_date"),
    )
    def refresh_data(n_clicks, cur_start, cur_end):
        df, status = load_data(cfg)
        msg = f"데이터 폴더: {status['data_dir']}  ·  파일 {status['n_files']}개, {status['n_rows']:,}행 로딩"
        if status["errors"]:
            msg += f"  ·  실패 {len(status['errors'])}건"
        if df.empty:
            return None, msg, [], [], [], None, None, None, None

        d_min = df["date"].min().date()
        d_max = df["date"].max().date()
        # 최초 로딩 시 기본 조회 구간은 최근 30일
        start = cur_start or max(d_min, d_max - timedelta(days=30)).isoformat()
        end = cur_end or d_max.isoformat()
        opts = lambda col: [{"label": v, "value": v} for v in sorted(df[col].unique())]
        return (
            df.to_json(date_format="iso", orient="split"),
            msg, opts("eqp_id"), opts("defect_type"), opts("resist"),
            d_min.isoformat(), d_max.isoformat(), start, end,
        )

    @app.callback(
        Output("kpi-plates", "children"),
        Output("kpi-defects", "children"),
        Output("kpi-avg", "children"),
        Output("kpi-over", "children"),
        Output("kpi-over", "style"),
        Output("g-trend", "figure"),
        Output("g-pareto", "figure"),
        Output("g-box", "figure"),
        Output("g-heatmap", "figure"),
        Output("tbl-recent", "data"),
        Input("store-data", "data"),
        Input("f-date", "start_date"),
        Input("f-date", "end_date"),
        Input("f-eqp", "value"),
        Input("f-type", "value"),
        Input("f-resist", "value"),
    )
    def update_view(data_json, start, end, eqps, types, resists):
        empty = figures.empty_figure()
        if not data_json:
            return "–", "–", "–", "–", {}, empty, empty, empty, empty, []

        df = pd.read_json(io.StringIO(data_json), orient="split")
        df["datetime"] = pd.to_datetime(df["datetime"])
        df["date"] = pd.to_datetime(df["date"])

        if start:
            df = df[df["date"] >= pd.Timestamp(date.fromisoformat(start[:10]))]
        if end:
            df = df[df["date"] <= pd.Timestamp(date.fromisoformat(end[:10]))]
        if eqps:
            df = df[df["eqp_id"].isin(eqps)]
        if types:
            df = df[df["defect_type"].isin(types)]
        if resists:
            df = df[df["resist"].isin(resists)]

        if df.empty:
            return "0", "0", "–", "–", {}, empty, empty, empty, empty, []

        # 판(mask) 단위 집계: 같은 검사에서 유형별 행이 나뉘어 있어도 매수는 중복 없이 센다.
        per_plate = df.groupby(["datetime", "lot_id", "mask_id", "eqp_id"])["defect_count"].sum()
        n_plates = len(per_plate)
        total_defects = int(df["defect_count"].sum())
        avg = per_plate.mean()

        over_style = {}
        over_txt = "–"
        if usl is not None and n_plates:
            over_rate = (per_plate > usl).mean() * 100
            over_txt = f"{over_rate:.1f}%"
            if over_rate > 0:
                over_style = {"color": CRITICAL}

        recent = df.sort_values("datetime", ascending=False).head(200).copy()
        recent["datetime"] = recent["datetime"].dt.strftime("%Y-%m-%d %H:%M")
        recent["defect_count"] = recent["defect_count"].astype(int)

        return (
            f"{n_plates:,}",
            f"{total_defects:,}",
            f"{avg:.1f}",
            over_txt,
            over_style,
            figures.daily_trend(df, usl),
            figures.defect_pareto(df),
            figures.eqp_box(df, usl),
            figures.eqp_type_heatmap(df),
            recent[["datetime", "lot_id", "mask_id", "eqp_id",
                    "resist", "defect_type", "defect_count"]].to_dict("records"),
        )

    return app
