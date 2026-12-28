import api_client as api
import streamlit as st
import styles


def go_to_login():
    st.session_state.auth_tab = "로그인"
    st.session_state.login_id = st.session_state.pop("registered_id")
    st.session_state.login_pw = ""


with st.container(key="welcome"):
    visual, fields = st.columns([1.45, 1], gap="large", vertical_alignment="center")
    with visual:
        names = api.idols()
        members = [api.profile(n) for n in api.MEMBERS if n in names]
        st.html(styles.cover(members))

    with fields, st.container(key="authbox"):
        st.html(styles.brand)
        login, signup = st.tabs(
            ["로그인", "회원가입"], key="auth_tab", on_change="rerun"
        )
        with login, st.form("login", border=False):
            login_id = st.text_input(
                "아이디", key="login_id", placeholder="아이디를 입력해 주세요"
            )
            password = st.text_input(
                "비밀번호",
                type="password",
                key="login_pw",
                placeholder="비밀번호를 입력해 주세요",
            )
            if st.form_submit_button("로그인", type="primary", width="stretch"):
                try:
                    data = api.request(
                        "POST",
                        "/auth/login",
                        body={"login_id": login_id.strip(), "password": password},
                    )
                except api.APIError as error:
                    st.error(str(error))
                else:
                    st.session_state.token = data["token"]
                    st.rerun()

        with signup, st.form("signup", border=False, clear_on_submit=True):
            new_id = st.text_input("아이디", key="signup_id")
            new_password = st.text_input("비밀번호", type="password", key="signup_pw")
            nickname = st.text_input("닉네임", key="nickname")
            if st.form_submit_button(
                "팬으로 가입하기", type="primary", width="stretch"
            ):
                try:
                    api.request(
                        "POST",
                        "/auth/signup",
                        body={
                            "login_id": new_id.strip(),
                            "password": new_password,
                            "nickname": nickname.strip(),
                        },
                    )
                except api.APIError as error:
                    st.error(str(error))
                else:
                    st.session_state.registered_id = new_id.strip()
        if st.session_state.get("registered_id"):
            with signup:
                st.success("가입이 완료됐어요. 새 계정으로 로그인해 주세요.")
                st.button("로그인 바로가기", on_click=go_to_login, width="stretch")
        st.caption(
            "회원가입은 팬 전용이에요. 매니저는 발급된 계정으로 로그인해 주세요."
        )
