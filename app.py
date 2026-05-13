import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(
    page_title="국내 주식 대시보드",
    page_icon="📈",
    layout="wide"
)

STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대자동차": "005380.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
    "셀트리온": "068270.KS",
    "POSCO홀딩스": "005490.KS",
    "KB금융": "105560.KS",
    "삼성SDI": "006400.KS",
    "LG화학": "051910.KS",
    "기아": "000270.KS",
    "신한지주": "055550.KS",
    "하나금융지주": "086790.KS",
    "현대모비스": "012330.KS",
    "SK텔레콤": "017670.KS",
    "삼성물산": "028260.KS",
    "한국전력": "015760.KS",
    "롯데케미칼": "011170.KS",
}

PERIOD_OPTIONS = {
    "1개월": "1mo",
    "3개월": "3mo",
    "6개월": "6mo",
    "1년": "1y",
    "2년": "2y",
}

st.title("국내 주식 대시보드")
st.caption(f"데이터 출처: Yahoo Finance  |  기준일: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

with st.sidebar:
    st.header("설정")
    selected_names = st.multiselect(
        "종목 선택",
        options=list(STOCKS.keys()),
        default=list(STOCKS.keys())[:5],
    )
    period_label = st.selectbox("조회 기간", list(PERIOD_OPTIONS.keys()), index=2)
    period = PERIOD_OPTIONS[period_label]
    chart_type = st.radio("차트 유형", ["캔들스틱", "라인"])
    show_volume = st.checkbox("거래량 표시", value=True)

if not selected_names:
    st.warning("왼쪽 사이드바에서 종목을 선택하세요.")
    st.stop()

selected_tickers = {name: STOCKS[name] for name in selected_names}


@st.cache_data(ttl=300)
def load_data(tickers: dict, period: str):
    data = {}
    info_data = {}
    for name, ticker in tickers.items():
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period)
            if not hist.empty:
                data[name] = hist
                info = stock.info
                info_data[name] = {
                    "현재가": info.get("currentPrice") or info.get("regularMarketPrice"),
                    "전일대비": info.get("regularMarketChangePercent"),
                    "시가총액": info.get("marketCap"),
                    "PER": info.get("trailingPE"),
                    "PBR": info.get("priceToBook"),
                    "52주 최고": info.get("fiftyTwoWeekHigh"),
                    "52주 최저": info.get("fiftyTwoWeekLow"),
                }
        except Exception:
            pass
    return data, info_data


with st.spinner("데이터 불러오는 중..."):
    hist_data, info_data = load_data(selected_tickers, period)

if not hist_data:
    st.error("데이터를 불러올 수 없습니다. 잠시 후 다시 시도하세요.")
    st.stop()

# ── 요약 카드 ──────────────────────────────────────────────────────────────────
st.subheader("종목 요약")
cols = st.columns(len(hist_data))
for col, (name, hist) in zip(cols, hist_data.items()):
    info = info_data.get(name, {})
    price = info.get("현재가")
    change = info.get("전일대비")
    if price is None and not hist.empty:
        price = hist["Close"].iloc[-1]
    color = "normal" if not change else ("inverse" if change < 0 else "off")
    with col:
        st.metric(
            label=name,
            value=f"{price:,.0f}원" if price else "N/A",
            delta=f"{change:.2f}%" if change else None,
        )

st.divider()

# ── 개별 차트 ─────────────────────────────────────────────────────────────────
st.subheader("주가 차트")
tab_names = list(hist_data.keys())
tabs = st.tabs(tab_names)

for tab, (name, hist) in zip(tabs, hist_data.items()):
    with tab:
        rows = 2 if show_volume else 1
        row_heights = [0.7, 0.3] if show_volume else [1]

        from plotly.subplots import make_subplots
        fig = make_subplots(
            rows=rows,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=row_heights,
        )

        if chart_type == "캔들스틱":
            fig.add_trace(
                go.Candlestick(
                    x=hist.index,
                    open=hist["Open"],
                    high=hist["High"],
                    low=hist["Low"],
                    close=hist["Close"],
                    name=name,
                    increasing_line_color="#e74c3c",
                    decreasing_line_color="#3498db",
                ),
                row=1, col=1,
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=hist.index,
                    y=hist["Close"],
                    mode="lines",
                    name=name,
                    line=dict(color="#e74c3c", width=2),
                ),
                row=1, col=1,
            )

        if show_volume:
            colors = [
                "#e74c3c" if c >= o else "#3498db"
                for c, o in zip(hist["Close"], hist["Open"])
            ]
            fig.add_trace(
                go.Bar(x=hist.index, y=hist["Volume"], name="거래량", marker_color=colors),
                row=2, col=1,
            )
            fig.update_yaxes(title_text="거래량", row=2, col=1)

        fig.update_layout(
            height=500 if show_volume else 380,
            margin=dict(l=10, r=10, t=30, b=10),
            xaxis_rangeslider_visible=False,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            plot_bgcolor="#0e1117",
            paper_bgcolor="#0e1117",
            font_color="#fafafa",
        )
        fig.update_yaxes(title_text="주가 (원)", row=1, col=1, gridcolor="#2d2d2d")
        fig.update_xaxes(gridcolor="#2d2d2d")
        st.plotly_chart(fig, use_container_width=True)

        info = info_data.get(name, {})
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("52주 최고", f"{info.get('52주 최고', 'N/A'):,.0f}원" if info.get("52주 최고") else "N/A")
        c2.metric("52주 최저", f"{info.get('52주 최저', 'N/A'):,.0f}원" if info.get("52주 최저") else "N/A")
        c3.metric("PER", f"{info.get('PER', 'N/A'):.2f}" if info.get("PER") else "N/A")
        c4.metric("PBR", f"{info.get('PBR', 'N/A'):.2f}" if info.get("PBR") else "N/A")

st.divider()

# ── 수익률 비교 ────────────────────────────────────────────────────────────────
st.subheader("기간 수익률 비교")

returns = {}
for name, hist in hist_data.items():
    if len(hist) >= 2:
        ret = (hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100
        returns[name] = round(ret, 2)

if returns:
    ret_df = pd.DataFrame.from_dict(returns, orient="index", columns=["수익률(%)"])
    ret_df = ret_df.sort_values("수익률(%)", ascending=True)
    colors = ["#e74c3c" if v >= 0 else "#3498db" for v in ret_df["수익률(%)"]]
    fig_bar = go.Figure(
        go.Bar(
            x=ret_df["수익률(%)"],
            y=ret_df.index,
            orientation="h",
            marker_color=colors,
            text=[f"{v:+.2f}%" for v in ret_df["수익률(%)"]],
            textposition="outside",
        )
    )
    fig_bar.update_layout(
        height=40 * len(ret_df) + 80,
        margin=dict(l=10, r=80, t=20, b=10),
        plot_bgcolor="#0e1117",
        paper_bgcolor="#0e1117",
        font_color="#fafafa",
        xaxis=dict(zeroline=True, zerolinecolor="#555", gridcolor="#2d2d2d"),
        yaxis=dict(gridcolor="#2d2d2d"),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# ── 정규화 가격 추이 ───────────────────────────────────────────────────────────
st.subheader("상대 가격 추이 (기준일 = 100)")
fig_norm = go.Figure()
for name, hist in hist_data.items():
    if not hist.empty:
        norm = hist["Close"] / hist["Close"].iloc[0] * 100
        fig_norm.add_trace(go.Scatter(x=hist.index, y=norm, mode="lines", name=name))

fig_norm.update_layout(
    height=400,
    margin=dict(l=10, r=10, t=20, b=10),
    plot_bgcolor="#0e1117",
    paper_bgcolor="#0e1117",
    font_color="#fafafa",
    yaxis=dict(gridcolor="#2d2d2d"),
    xaxis=dict(gridcolor="#2d2d2d"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig_norm, use_container_width=True)

# ── 원본 데이터 테이블 ─────────────────────────────────────────────────────────
with st.expander("원본 데이터 보기"):
    selected_for_table = st.selectbox("종목 선택", list(hist_data.keys()), key="table_select")
    df_show = hist_data[selected_for_table].copy()
    df_show.index = df_show.index.strftime("%Y-%m-%d")
    df_show = df_show[["Open", "High", "Low", "Close", "Volume"]].rename(
        columns={"Open": "시가", "High": "고가", "Low": "저가", "Close": "종가", "Volume": "거래량"}
    )
    st.dataframe(df_show.sort_index(ascending=False), use_container_width=True)
    csv = df_show.to_csv(encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button("CSV 다운로드", csv, f"{selected_for_table}.csv", "text/csv")
