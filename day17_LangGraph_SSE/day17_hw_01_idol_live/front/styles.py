"""별편지 화면의 색과 레이아웃. API에서 받은 문자열은 HTML로 해석하지 않는다."""

from datetime import datetime
from html import escape

import streamlit as st

brand = '<div class="brand"><span>✦</span> 별편지</div>'
COLORS = {
    4: ("#292b46", "#cccfee", "#494b72"),
    5: ("#893f61", "#ffe1e6", "#a66777"),
    6: ("#224bab", "#ffb571", "#4276cb"),
}


def theme(number: int):
    ink, accent, glow = COLORS.get(number, COLORS[4])
    st.html(f"<style>.stApp {{--ink:{ink};--accent:{accent};--glow:{glow}}}</style>")


def account(me: dict) -> str:
    role = "매니저" if me["role"] == "manager" else "팬"
    return f'<div class="account">{escape(me["nickname"])} <small>{role}</small></div>'


def cover(members: list[dict]) -> str:
    photos = "".join(
        f'<img class="member{i}" src="{escape(m["image_url"])}" alt="{escape(m["name"])}">'
        for i, m in enumerate(members)
    )
    return f"""<div class="cover">
        <div class="orbit"></div><div class="constellation">✧　 ✦ 　 ✧</div>
        <div class="trio">{photos}</div>
        <div class="greeting">오늘도 너를 기다리고 있어</div></div>"""


def portrait(p: dict) -> str:
    return f"""<div class="portrait">
      <img src="{escape(p["image_url"])}" alt="{escape(p["name"])}">
      <div class="signature"><strong>{escape(p["name"])}</strong>　{p["age"]}세
      <div>{escape(p["catchphrase"])}</div></div></div>"""


def memo_title(name: str) -> str:
    label = {"강태준": "태준이가", "한이든": "이든이가", "차도하": "도하가"}.get(
        name, name + " 님이"
    )
    return f"<b>{escape(label)} 기억하는 나</b>"


def chat_header(p: dict) -> str:
    name = p["name"]
    particle = "과" if (ord(name[-1]) - ord("가")) % 28 else "와"
    return f"""<div class="chat-head">
      <img class="avatar" alt="" src="{escape(p["image_url"])}">
      <b>{escape(name)}{particle}의 대화</b><span>✦</span></div>"""


def first_message(p: dict) -> str:
    return f"""<div class="first"><img src="{escape(p["image_url"])}" alt="">
    <b>{escape(p["name"])}에게 첫 메시지를 보내 보세요</b>
    <span>다음 라이브 일정을 물어보거나 오늘 하루를 들려주세요.</span></div>"""


def bubble(p: dict, sender: str, text: str, photo: str | None = None) -> str:
    avatar = ""
    if sender == "idol":
        avatar = f'<img class="avatar" alt="{escape(p["name"])}" src="{escape(p["image_url"])}">'
    image = (
        f'<img class="received" src="{escape(photo)}" alt="대화에서 받은 사진">'
        if photo
        else ""
    )
    return f'<div class="line {sender}">{avatar}<div><div class="bubble">{escape(text)}</div>{image}</div></div>'


def waiting(name: str) -> str:
    return {
        "강태준": "잠깐만. 조금만 기다려 봐.",
        "한이든": "이든이가 답장을 쓰고 있어요 ♡",
        "차도하": "오케이! 잠깐만 기다려 줘!",
    }.get(name, "답변을 기다리고 있어요.")


def schedule(row: dict):
    dt = datetime.fromisoformat(row["starts_at"])
    st.html(f"""<div class="event"><b>{dt:%m.%d}</b>
    <div><small>{dt:%H:%M}　{escape(row["kind"])}</small><br>{escape(row["title"])}</div></div>""")


def apply():
    st.html("""
<style>
.stApp {
  --ink:#30345c; --accent:#cbcfee; --glow:#545985;
  background:radial-gradient(ellipse at 15% 30%,#282e56,transparent 60%),#0d1026;
  color:#f5f6ff; font-family:"Apple SD Gothic Neo","Malgun Gothic",sans-serif;
}
header[data-testid="stHeader"] {display:none}
[data-testid="stMainBlockContainer"] {max-width:1190px;padding:1.4rem 2.3rem 3rem}
.st-key-topbar {padding-bottom:1rem;border-bottom:1px solid #e3eaff29}
.brand,.greeting,.signature strong {font-family:"AppleMyungjo","Batang",serif;font-weight:700}
.brand {font-size:1.65rem;letter-spacing:.04em;white-space:nowrap;margin-right:1rem}
.brand span,.constellation {color:#bac7ff}
.account small {background:#ffffff18;color:#dce1ff;padding:4px 8px;border-radius:20px}
.st-key-topbar a,.st-key-topbar a p,.st-key-topbar button {color:#f5f6ff!important}
.st-key-topbar a:hover,.st-key-topbar a[aria-current="page"] {background:#ffffff18!important}
.st-key-members {padding:.3rem 0}
.st-key-members button {background:transparent;color:#f7f8ff;border:1px solid #ffffff38;border-radius:40px;padding:.55rem 1.25rem}
.st-key-members button[kind="primary"],.st-key-members button:hover {background:var(--accent);color:#141735;border-color:transparent}
.st-key-members [role="group"]:has(input) {border-radius:40px;background:#ffffff10;border:1px solid #ffffff38}
.st-key-members [role="group"] :is(input,button,svg),.st-key-members input::placeholder {color:#e4e8ff;background:transparent;opacity:1}
.st-key-members [role="group"] input {padding-left:1rem}
:is(.st-key-profile,.st-key-chat,.st-key-authbox,.st-key-events,.st-key-newEvent) {
  background:#fcfcff;color:#20233d;border-radius:22px;padding:1.45rem;
  --text-color:#20233d;--primary-color:var(--ink);--secondary-background-color:#eef0f8;--background-color:#fcfcff;
}
:is(.st-key-authbox,.st-key-events,.st-key-newEvent,.st-key-chat,.st-key-profile)
:is(label,h3,[data-testid="stCaptionContainer"],summary,[role="tab"],[data-testid="stText"]) {color:#323651}
:is(.st-key-profile,.st-key-events,.st-key-newEvent,.st-key-authbox,.st-key-chat) :is(button[kind="primary"],button[kind="primaryFormSubmit"]) {background:var(--ink);color:white;border-color:transparent}
:is(.st-key-profile,.st-key-chat,.st-key-authbox,.st-key-newEvent,.st-key-events) button[kind="secondary"] {background:#f3f4fa;color:var(--ink);border-color:#dce0ef}
:is(.st-key-profile,.st-key-chat,.st-key-authbox,.st-key-newEvent,.st-key-events)
:is([data-testid="stTextInputRootElement"],[role="group"]:has(input),[data-testid="stChatInput"],textarea,input) {background:#eef0f8;color:#20233d}
:is(.st-key-profile,.st-key-authbox) [role="tab"][aria-selected="true"]>div:last-child:not([data-testid]) {background:var(--ink)}
:is(.st-key-profile,.st-key-authbox) [role="tab"] {flex:1;justify-content:center}
.st-key-profile {padding-top:0}
.portrait,.cover {position:relative;overflow:hidden;isolation:isolate}
.portrait {height:284px;margin:0 -1.45rem;border-radius:22px 22px 0 0;
  background:radial-gradient(ellipse at 54% 68%,var(--accent),var(--glow) 56%,var(--ink))}
.portrait img {position:absolute;bottom:0;left:50%;transform:translateX(-50%);height:96%}
.portrait:before,.portrait:after {content:"✦";color:white;position:absolute;left:14%;top:22%;font-size:1.3rem}
.portrait:after {left:78%;top:12%;font-size:2rem}
.signature {position:absolute;bottom:0;width:100%;padding:3rem 1.4rem 1.2rem;
  background:linear-gradient(transparent,#0c0d23ec);color:white;font-size:.9rem}
.signature strong {font-size:1.6rem}
:is(.st-key-authbox,.st-key-chat,.st-key-newEvent) :is(input,textarea)::placeholder {color:#60647b;opacity:1}
:is(.st-key-authbox,.st-key-newEvent,.st-key-events)
:is([role="group"],[data-testid="stTextInputRootElement"]) button {background:#eef0f8;color:#323651}
.st-key-chat [data-testid="stChatInput"] {border-radius:18px;border:1px solid #dce0ef}
.st-key-chat [data-testid="stChatInput"]>div {background:#eef0f8}
.st-key-chat [data-testid="stChatInput"]:focus-within {outline:2px solid var(--glow)}
.st-key-chat [data-testid="stChatInputSubmitButton"]:enabled {background:var(--ink);color:#fff}
.st-key-chat .line {padding-right:.6rem}
.chat-head,.line,.event {display:flex;align-items:center;gap:.7rem}
.chat-head {border-bottom:1px solid #e4e6ef;padding-bottom:1rem;font-size:1.13rem}
.chat-head span {margin-left:auto;color:var(--glow)}
.avatar,.first img {width:40px;height:40px;border-radius:50%;background:var(--accent);object-fit:cover}
.first {display:flex;height:530px;align-items:center;justify-content:center;flex-direction:column;gap:.9rem;text-align:center}
.first img {width:104px;height:104px}
.first b {font-size:1.15rem}
.first span,.event small {font-size:.88rem;color:#656984}
.line {align-items:flex-start;margin:.35rem 0}
.line>div {max-width:78%}
.line.user {justify-content:flex-end}
.bubble {padding:.72rem 1.05rem;line-height:1.6;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:4px 18px 18px;background:#edefF7;width:fit-content}
.user .bubble {background:var(--ink);color:white;border-radius:18px 4px 18px 18px}
.received {display:block;width:min(300px,100%);max-height:335px;object-fit:contain;object-position:left;margin-top:.6rem;border-radius:14px}
.event {padding:.7rem 0;gap:1rem;border-top:1px solid #e4e6ef;overflow-wrap:anywhere}
.event b {color:var(--ink)}
.st-key-welcome {padding-top:clamp(1rem,12vh,10rem)}
.st-key-authbox {padding:2.2rem}
.st-key-authbox .brand {text-align:center;font-size:2.2rem}
.st-key-authbox .brand span {color:#6977b9}
.cover {height:clamp(420px,58vh,590px)}
.orbit {position:absolute;inset:14% 8% 11%;border:1px solid #d2d9fe77;border-radius:50%;transform:rotate(-18deg);background:radial-gradient(#7885c77a,transparent 70%)}
.constellation {position:absolute;top:0;width:100%;text-align:center;font-size:1.4rem}
.trio {position:absolute;inset:0 0 10%;mask-image:linear-gradient(#000 62%,transparent 94%)}
.trio img {position:absolute;width:60%;max-height:87%;object-fit:contain;bottom:0}
.member0 {left:20%;z-index:1;bottom:4%!important}
.member1 {left:-7%;transform:scale(.91);transform-origin:bottom}
.member2 {right:-7%;transform:scale(.91);transform-origin:bottom}
.greeting {position:absolute;bottom:4%;width:100%;text-align:center;font-size:clamp(1.2rem,2vw,1.75rem);color:#eff1ff}
.manager-title {color:#fff;font-size:1.75rem}
@media(max-width:760px){
  [data-testid="stMainBlockContainer"] {padding:1rem .8rem 2rem}
  .st-key-welcome {padding-top:0}
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-chat) {flex-direction:column-reverse;gap:1rem}
  .st-key-topbar {gap:.2rem}
  .st-key-topbar a p,.st-key-topbar button p {font-size:.82rem}
  .cover {height:clamp(240px,74vw,380px)}
  .portrait {height:188px}
  .st-key-authbox,.st-key-chat {padding:1rem}
  .st-key-members button {padding:.35rem .65rem}
  .account {display:none}
  .brand {margin-right:0;font-size:1.2rem}
  .first {height:325px}
  .st-key-chat [class*="st-key-history"] {max-height:52dvh}
}
</style>
""")
