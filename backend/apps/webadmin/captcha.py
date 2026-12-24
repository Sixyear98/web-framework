"""图形验证码生成：4 位字符 PNG（data URL），答案写入 Redis（TTL 120 秒，一次性）。"""

import base64
import io
import random
import string
import uuid

from PIL import Image, ImageDraw, ImageFont

from . import redis_client
from .constants import CAPTCHA_TTL_SECONDS, REDIS_CAPTCHA_PREFIX

CHARS = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
CODE_LENGTH = 4
WIDTH = 120
HEIGHT = 40


def _font():
    try:
        return ImageFont.truetype("arial.ttf", 26)
    except OSError:
        try:
            return ImageFont.load_default(size=26)
        except TypeError:
            return ImageFont.load_default()


def _render_image(code: str) -> str:
    image = Image.new("RGB", (WIDTH, HEIGHT), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    for _ in range(12):
        color = tuple(random.randint(150, 249) for _ in range(3))
        draw.line(
            (
                random.randint(0, WIDTH),
                random.randint(0, HEIGHT),
                random.randint(0, WIDTH),
                random.randint(0, HEIGHT),
            ),
            fill=color,
        )
    font = _font()
    for index, char in enumerate(code):
        color = tuple(random.randint(0, 99) for _ in range(3))
        draw.text((15 + index * 25, random.randint(2, 8)), char, fill=color, font=font)
    out = io.BytesIO()
    image.save(out, format="PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def generate():
    code = "".join(random.choice(CHARS) for _ in range(CODE_LENGTH))
    captcha_id = str(uuid.uuid4())
    redis_client.set_with_expire(
        REDIS_CAPTCHA_PREFIX + captcha_id, code, CAPTCHA_TTL_SECONDS
    )
    return {"captchaId": captcha_id, "image": _render_image(code)}


def verify(captcha_id: str, code: str) -> bool:
    key = REDIS_CAPTCHA_PREFIX + captcha_id
    expected = redis_client.get(key)
    redis_client.delete(key)
    return expected is not None and str(code).upper() == str(expected).upper()
