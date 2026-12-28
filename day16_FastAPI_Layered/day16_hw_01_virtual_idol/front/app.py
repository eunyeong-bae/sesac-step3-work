import api_client as api
import streamlit as st
import styles

st.set_page_config(page_title="별편지", page_icon="✦", layout="wide")
state = st.session_state
styles.apply()


def logout():
    state.clear()


def main():
    token = state.get("token")
    if not token:
        login = st.navigation(
            [st.Page("auth.py", title="별편지 · 로그인")], position="hidden"
        )
        if notice := state.pop("notice", None):
            st.warning(notice)
        login.run()
        return

    me = api.request("GET", "/auth/me", token=token)
    pages = [st.Page("fan.py", title="팬 페이지", default=True)]
    if me["role"] == "manager":
        pages.append(st.Page("manager.py", title="일정 관리"))
    page = st.navigation(pages, position="hidden")
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.html(styles.brand, width="content")
        with st.container(
            horizontal=True, width="stretch", vertical_alignment="center"
        ):
            for item in pages:
                st.page_link(item, width="content")
        st.html(styles.account(me), width="content")
        st.button("로그아웃", on_click=logout, key="logout", type="tertiary")
    page.run()


try:
    main()
except api.APIError as error:
    if error.status == 401 and state.get("token"):
        logout()
        state.notice = "로그인이 만료됐어요. 다시 로그인해 주세요."
        st.rerun()
    st.error(str(error))
    if st.button("다시 불러오기"):
        st.rerun()
