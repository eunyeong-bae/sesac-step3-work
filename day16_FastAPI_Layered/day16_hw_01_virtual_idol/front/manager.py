from datetime import datetime, time

import api_client as api
import streamlit as st
import styles

state = st.session_state
names = api.idols()
if not names:
    st.info("아직 등록된 아이돌이 없어요.")
    st.stop()

st.html('<h1 class="manager-title">일정 관리</h1>')
form, listing = st.columns([1, 1.25], gap="medium")
with form, st.container(key="newEvent"):
    st.subheader("새 일정 등록")
    with st.form("schedule", border=False):
        number = st.selectbox(
            "아이돌", list(names), format_func=names.__getitem__, key="artist"
        )
        title = st.text_input("일정 제목", placeholder="예) 편지 읽어 주는 밤")
        kind = st.selectbox(
            "일정 종류", ["라이브 방송", "팬미팅", "콘서트", "뮤지컬", "신곡 공개"]
        )
        date_col, time_col = st.columns(2)
        day = date_col.date_input(
            "날짜", datetime.now(api.KST).date(), format="YYYY-MM-DD"
        )
        clock = time_col.time_input("시간 (한국 시각)", time(20), step=60)
        if st.form_submit_button("일정 등록", type="primary", width="stretch"):
            if day and clock and number:
                starts_at = datetime.combine(day, clock).isoformat(timespec="minutes")
                try:
                    api.request(
                        "POST",
                        "/manager/schedules",
                        token=state.token,
                        body={
                            "idol_number": number,
                            "title": title.strip(),
                            "kind": kind,
                            "starts_at": starts_at,
                        },
                    )
                except api.APIError as error:
                    if error.status == 401:
                        raise
                    st.error(str(error))
                else:
                    state.filter_artist = number
                    state.filter_year = day.year
                    state.filter_month = day.month
                    st.success("일정을 등록했어요. 목록에서 확인해 주세요.")

with listing, st.container(key="events"):
    st.subheader("등록된 일정")
    now = datetime.now(api.KST)
    state.setdefault("filter_year", now.year)
    state.setdefault("filter_month", now.month)
    artist, year, month = st.columns([1.4, 1, 1])
    selected = artist.selectbox(
        "아이돌 선택", list(names), format_func=names.__getitem__, key="filter_artist"
    )
    yyyy = year.selectbox(
        "연도", range(now.year - 10, now.year + 11), key="filter_year"
    )
    mm = month.selectbox(
        "월", range(1, 13), format_func=lambda m: f"{m}월", key="filter_month"
    )
    if selected and yyyy and mm:
        rows = api.schedules(selected, f"{yyyy:04d}-{mm:02d}")
        st.caption(f"{names[selected]} · {yyyy}년 {mm}월 · 한국 시각")
        if not rows:
            st.info("이 달에 등록된 일정이 없어요.")
        for row in rows:
            styles.schedule(row)
