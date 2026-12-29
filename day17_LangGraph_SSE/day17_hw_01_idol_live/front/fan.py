from concurrent.futures import ThreadPoolExecutor
from time import monotonic

import api_client as api
import streamlit as st
import styles

state = st.session_state


def select_idol(number: int):
    if state.get("idol") != number:
        state.month = api.current_month()
    state.idol = number
    state.pop("delete_memo", None)
    if number in api.MEMBERS:
        state.pop("other", None)


def select_other():
    if state.other is not None:
        select_idol(state.other)
    elif state.idol not in api.MEMBERS:
        state.other = state.idol


def members(names: dict[int, str]):
    with st.container(key="members", horizontal=True, vertical_alignment="center"):
        for number in api.MEMBERS:
            if number in names:
                prefix = "✦ " if number == state.idol else ""
                st.button(
                    prefix
                    + names[number]
                    + (
                        " ···"
                        if number in state.jobs
                        else " •"
                        if number in state.unread
                        else ""
                    ),
                    key=f"member{number}",
                    type="primary" if number == state.idol else "secondary",
                    on_click=select_idol,
                    args=(number,),
                )
        others = [n for n in names if n not in api.MEMBERS]
        if others:
            if state.idol in others and "other" not in state:
                state.other = state.idol
            st.selectbox(
                "다른 아이돌",
                others,
                format_func=names.__getitem__,
                index=None,
                placeholder="다른 아이돌",
                label_visibility="collapsed",
                key="other",
                on_change=select_other,
                width=145,
            )


def move_month(step: int):
    year, month = map(int, state.month.split("-"))
    year, index = divmod(year * 12 + month - 1 + step, 12)
    state.month = f"{year:04d}-{index + 1:02d}"


def schedule_panel(number: int):
    state.setdefault("month", api.current_month())
    with st.container(
        horizontal=True, vertical_alignment="center", horizontal_alignment="center"
    ):
        st.button(
            "‹",
            key="prev",
            help="이전 달",
            on_click=move_month,
            args=(-1,),
        )
        st.html(f"<b>{state.month[:4]}년 {int(state.month[5:])}월</b>", width="content")
        st.button(
            "›",
            key="next",
            help="다음 달",
            on_click=move_month,
            args=(1,),
        )
    rows = api.schedules(number, state.month)
    if not rows:
        st.caption("이번 달에 공개된 일정이 없어요.")
    for row in rows:
        styles.schedule(row)


def memo_panel(number: int, name: str):
    st.html(styles.memo_title(name))
    st.caption(
        "직접 알려 준 근황·취향·계획을 기억해요. ‘내일’처럼 시점이 필요한 말에는 대화한 날짜가 붙어요."
    )
    rows = api.request(
        "GET", "/memos", token=state.token, params={"idol_number": number}
    )
    if not rows:
        st.caption("아직 기억해 둔 이야기가 없어요.")
    for row in rows:
        memo = row["memo_number"]
        with st.container(horizontal=True, vertical_alignment="center"):
            st.text(row["content"])
            if st.button("삭제", key=f"delete{memo}"):
                state.delete_memo = memo
        if state.get("delete_memo") == memo:
            st.caption("메모를 지워도 이전 대화는 남아요. 삭제할까요?")
            with st.container(horizontal=True):
                if st.button("삭제 확인", key=f"confirm{memo}", type="primary"):
                    state.pop("delete_memo")
                    api.request("DELETE", f"/memos/{memo}", token=state.token)
                    st.rerun()
                if st.button("취소", key=f"cancel{memo}"):
                    state.pop("delete_memo")
                    st.rerun()


@st.cache_resource
def workers():
    return ThreadPoolExecutor(max_workers=8)


def queue_message(number: int):
    # 작업 스레드에는 요청 값만 넘긴다. 화면과 회원별 상태는 화면 스레드에서만 다룬다.
    text = state[f"draft_{number}"].strip()
    if number in state.jobs:
        state[f"draft_{number}"] = text
        state.errors[number] = "답변이 도착하면 이어서 보내 주세요."
    elif not text:
        state.errors[number] = "메시지를 입력해 주세요."
    else:
        state.errors.pop(number, None)
        future = workers().submit(
            api.request,
            "POST",
            f"/idols/{number}/messages",
            token=state.token,
            body={"message": text},
        )
        state.jobs[number] = (future, text, monotonic())


def collect_replies():
    for number, (future, _, _) in list(state.jobs.items()):
        if not future.done():
            continue
        del state.jobs[number]
        try:
            future.result()
        except api.APIError as error:
            if error.status == 401:
                raise
            state.errors[number] = str(error)
        else:
            state.errors.pop(number, None)
            if number != state.idol:
                state.unread.add(number)


def wait_for_replies(profile: dict):
    # 대기 중인 경우에만 짧은 간격으로 작업 완료 여부를 확인한다.
    @st.fragment(run_every=0.8)
    def poll():
        if any(job[0].done() for job in state.jobs.values()):
            st.rerun()
        current = state.jobs.get(profile["idol_number"])
        if current:
            elapsed = int(monotonic() - current[2])
            st.caption(f"{styles.waiting(profile['name'])}  ·  {elapsed}초")
            st.caption("사진은 1분 이상 걸릴 수 있어요. 다른 멤버와 대화해도 괜찮아요.")

    poll()


def chat(profile: dict):
    number = profile["idol_number"]
    name = profile["name"]
    history = api.request("GET", f"/idols/{number}/messages", token=state.token)
    st.html(styles.chat_header(profile))
    job = state.jobs.get(number)
    with st.container(
        height=560, border=False, autoscroll=True, key=f"history{number}"
    ):
        if not history and not job:
            st.html(styles.first_message(profile))
        for row in history:
            st.html(
                styles.bubble(profile, row["sender"], row["content"], row["photo_url"])
            )
        if job and not job[0].done():
            st.html(styles.bubble(profile, "user", job[1]))
        if state.jobs:
            wait_for_replies(profile)

    # 입력창을 매번 비활성화하면 브라우저의 커서가 사라진다.
    st.chat_input(
        f"{name}에게 메시지 보내기",
        key=f"draft_{number}",
        on_submit=queue_message,
        args=(number,),
    )
    if error := state.errors.get(number):
        st.warning(error)
        if st.button("대화 다시 불러오기"):
            state.errors.pop(number)
            st.rerun()


def main():
    names = api.idols()
    if not names:
        st.info("아직 등록된 아이돌이 없어요.")
        return
    if state.get("idol") not in names:
        select_idol(next(iter(names)))
    number = state.idol
    profile = api.profile(number)
    state.setdefault("jobs", {})
    state.setdefault("unread", set())
    state.setdefault("errors", {})
    collect_replies()
    state.unread.discard(number)
    styles.theme(number)
    members(names)
    left, right = st.columns([1, 2], gap="medium")
    with left, st.container(key="profile"):
        st.html(styles.portrait(profile))
        with st.expander("프로필 더 보기"):
            st.text(profile["personality"])
            st.text("좋아하는 것 · " + ", ".join(profile["likes"]))
        schedule, memo = st.tabs(["일정", "메모"], key="info")
        with schedule:
            schedule_panel(number)
        with memo:
            memo_panel(number, profile["name"])
    with right, st.container(key="chat"):
        chat(profile)


main()
