"""사진 도구에서만 사용하는 Codex CLI 실행부. 팬의 원문과 인증 정보는 넘기지 않는다."""

import json
import os
import re
import secrets
import shutil
import signal
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Literal

from PIL import Image
from pydantic import BaseModel, ConfigDict

from app.core.config import settings


class Scene(BaseModel):
    """모델이 선택할 수 있는 장면 요소. 경로, 명령어, 자유 입력은 받지 않는다."""

    model_config = ConfigDict(extra="forbid")
    location: Literal[
        "연습실",
        "카페",
        "농구장",
        "체육관",
        "공원",
        "바닷가",
        "집",
        "무대",
        "대기실",
        "녹음실",
        "라디오 스튜디오",
        "도서관",
        "학교",
        "거리",
        "정원",
        "놀이공원",
        "스튜디오",
    ]
    action: Literal[
        "거울 셀카",
        "셀카",
        "춤 연습",
        "노래하기",
        "라이브 방송",
        "라디오 진행",
        "농구하기",
        "운동하기",
        "산책",
        "책 읽기",
        "팬 편지 읽기",
        "딸기 케이크 먹기",
        "커피 마시기",
        "휴식",
        "손하트",
        "브이",
        "손 흔들기",
        "포즈 취하기",
    ]
    outfit: Literal[
        "프로필 의상",
        "연습복",
        "운동복",
        "후드티",
        "흰 티셔츠",
        "검은 티셔츠",
        "셔츠",
        "니트",
        "무대 의상",
        "편안한 일상복",
        "정장",
    ] = "프로필 의상"
    expression: Literal[
        "자연스러운 표정",
        "밝은 미소",
        "살짝 미소",
        "장난스러운 표정",
        "차분한 표정",
        "집중한 표정",
        "윙크",
    ] = "자연스러운 표정"


def _find_png(stdout: str) -> Path:
    # 실행 결과에 적힌 임의 경로는 사용하지 않고 이번 실행의 스레드만 찾는다.
    for line in stdout.splitlines():
        if not line.startswith("{"):
            continue
        event = json.loads(line)
        if event.get("type") == "thread.started":
            thread = event["thread_id"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", thread):
                break
            home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
            folder = home / "generated_images" / thread
            if folder.is_symlink():
                break
            files = [
                p for p in folder.glob("*.png") if p.is_file() and not p.is_symlink()
            ]
            if files:
                return max(files, key=lambda p: p.stat().st_mtime)
    raise ValueError("이번 요청에서 만들어진 PNG를 찾지 못했습니다.")


def generate_photo(idol: dict[str, Any], scene: Scene) -> str:
    profile = (settings.profiles_dir / idol["image"]).resolve()
    if profile.parent != settings.profiles_dir.resolve() or not profile.is_file():
        raise ValueError("프로필 사진이 없습니다.")

    prompt = f"""이미지 생성 도구로 첨부한 원본의 가상 아이돌 한 명만 그린 PNG 한 장을 만들어라.
원본의 얼굴 비율, 눈매, 머리색, 피부색, 체형, 선화와 채색을 유지한다.
외모 참고 정보는 {idol["look"]}
의상과 자세는 아래 장면에 맞게 바꾼다. 깨끗한 차림으로 얼굴이 잘 보이게 한다.
장소는 {scene.location}, 행동은 {scene.action}, 의상은 {scene.outfit}, 표정은 {scene.expression}.
실존 인물, 다른 사람, 성적 표현, 노출, 흡연, 음주, 불결한 모습, 글자와 워터마크는 금지한다.
이미지 생성 외의 작업은 하지 않는다."""
    # 프로젝트와 분리한 빈 작업 폴더에서 시작한다. 입력은 참조 PNG와 검증된 장면뿐이다.
    with TemporaryDirectory() as work:
        command = [
            "codex",
            "exec",
            "--skip-git-repo-check",
            "--ignore-user-config",
            "--no-subagents",
            "--disable",
            "shell_tool",
            "-s",
            "read-only",
            "-m",
            "gpt-6-luna",
            "--image",
            str(profile),
            "--json",
            "-",
        ]
        env = {
            k: os.environ[k]
            for k in (
                "PATH",
                "HOME",
                "CODEX_HOME",
                "LANG",
                "TMPDIR",
                "USER",
                "SystemRoot",
            )
            if k in os.environ
        }
        with subprocess.Popen(
            command,
            cwd=work,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        ) as process:
            try:
                stdout, _ = process.communicate(prompt, timeout=settings.photo_timeout)
            except subprocess.TimeoutExpired:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/T", "/F", "/PID", str(process.pid)],
                        capture_output=True,
                    )
                else:
                    os.killpg(process.pid, signal.SIGKILL)
                process.communicate()
                raise
            if process.returncode:
                raise RuntimeError("Codex 이미지 생성 실패")

    source = _find_png(stdout)
    with Image.open(source, formats=["PNG"]) as image:
        image.verify()
    filename = secrets.token_hex(24) + ".png"
    shutil.copyfile(source, settings.photos_dir / filename)
    return filename
