from pydantic import BaseModel, Field, conlist, constr, field_validator, ValidationInfo


def _washed(hexc):
    h = str(hexc).lstrip("#")
    if len(h) != 6:
        return True
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    mx, mn = max(r, g, b), min(r, g, b)
    sat = 0 if mx == 0 else (mx - mn) / mx
    return mx > 235 or sat < 0.25


VIVID = [
    ("#4b3fbf", "#8f7ff0"), ("#d97706", "#fbbf24"), ("#0f766e", "#5eead4"),
    ("#be123c", "#fb7185"), ("#1e3a8a", "#60a5fa"), ("#7c3aed", "#c4b5fd"),
    ("#166534", "#86efac"), ("#9a3412", "#fdba74"),
]


def _s(v, d="", n=0):
    if v is None or isinstance(v, bool):
        return d
    if not isinstance(v, str):
        v = str(v)
    v = v.strip()
    return v[:n] if n and len(v) > n else (v or d)


def _frac(v, d, div):
    """Доля 0..1; если пришло >1.5 — считаем пикселями и делим на div."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return d
    if v > 1.5:
        v = v / div
    return max(0., min(1., v))


class Bubble(BaseModel):
    who: str = "other"
    text: str = ""

    @field_validator("who", mode="before")
    @classmethod
    def _who(cls, v):
        v = _s(v, "other")
        return v if v in ("me", "other") else "other"

    @field_validator("text", mode="before")
    @classmethod
    def _t(cls, v):
        return _s(v, "", 40)


class Actor(BaseModel):
    sprite: str = "guy"
    x: float = .5
    y: float = .65
    s: float = 1.
    expr: str = "smile"
    tie: bool = False
    chat: list[Bubble] = []
    checks: list[str] = []
    text: str = ""
    pal: dict = {}
    state: dict = {}
    emoji: str = ""
    on: str = ""
    hold: str = ""
    rot: float = 0.
    id: str = ""
    state: dict = {}
    emoji: str = ""
    on: str = ""
    hold: str = ""
    rot: float = 0.
    id: str = ""

    @field_validator("sprite", mode="before")
    @classmethod
    def _sp(cls, v):
        return _s(v, "guy")

    @field_validator("x", mode="before")
    @classmethod
    def _x(cls, v):
        return _frac(v, .5, 540.0)

    @field_validator("y", mode="before")
    @classmethod
    def _y(cls, v):
        return _frac(v, .65, 960.0)

    @field_validator("s", mode="before")
    @classmethod
    def _s(cls, v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return 1.
        if v > 2:
            v = v / 100.0
        return max(.3, min(2., v))

    @field_validator("expr", mode="before")
    @classmethod
    def _ex(cls, v):
        v = _s(v, "smile")
        return v if v in ("smile", "shock", "happy") else "smile"

    @field_validator("text", mode="before")
    @classmethod
    def _tx(cls, v):
        return _s(v, "", 24)

    @field_validator("checks", mode="before")
    @classmethod
    def _ck(cls, v):
        if not isinstance(v, list):
            return []
        return [_s(c, "", 16) for c in v if c is not None][:3]

    @field_validator("chat", mode="before")
    @classmethod
    def _ch(cls, v):
        return v if isinstance(v, list) else []

    @field_validator("pal", mode="before")
    @classmethod
    def _pl(cls, v):
        return v if isinstance(v, dict) else {}

    @field_validator("tie", mode="before")
    @classmethod
    def _ti(cls, v):
        return bool(v)

    @field_validator("state", mode="before")
    @classmethod
    def _st(cls, v):
        return v if isinstance(v, dict) else {}

    @field_validator("emoji", "on", "hold", "id", mode="before")
    @classmethod
    def _s4(cls, v):
        return _s(v, "", 16)

    @field_validator("rot", mode="before")
    @classmethod
    def _rt(cls, v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.


class Sticker(BaseModel):
    text: str = ""
    x: float = .5
    y: float = 250.0
    size: float = 32.0
    bg: str = "#ffd23f"
    fg: str = "#111111"

    @field_validator("text", mode="before")
    @classmethod
    def _text(cls, v):
        return _s(v, "!", 18).upper()

    @field_validator("x", mode="before")
    @classmethod
    def _x(cls, v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return .5
        if v > 1.5:
            v = v / 540.0
        return max(.15, min(.85, v))     # не обрезаем по краям

    @field_validator("y", mode="before")
    @classmethod
    def _y(cls, v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return 300.0
        if v <= 1.5:
            v = v * 960.0
        return max(150., min(720., v))   # не лезем на шапку и субтитры

    @field_validator("size", mode="before")
    @classmethod
    def _size(cls, v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return 32.0
        if v <= 1.5:
            v = v * 40.0
        return max(14., min(52., v))

    @field_validator("bg", "fg", mode="before")
    @classmethod
    def _hex(cls, v):
        v = _s(v, "#ffd23f")
        return v if v.startswith("#") and len(v) in (4, 7) else "#ffd23f"


class Scene(BaseModel):
    bg: list[str] = Field(default_factory=lambda: list(VIVID[0]))
    particles: str = "spark"
    vo: str = ""
    stickers: list[Sticker] = []
    actors: list[Actor] = []
    punch: float | None = None
    events: list[dict] = []
    scene_bg: str = "none"
    badge: str = ""
    events: list[dict] = []
    scene_bg: str = "none"

    @field_validator("bg", mode="before")
    @classmethod
    def _bg(cls, v, info: ValidationInfo):
        idx = (info.data.get("_idx") or 0) if isinstance(info.data, dict) else 0
        if isinstance(v, list) and len(v) == 2 and not any(_washed(c) for c in v):
            return [str(c) for c in v]
        return list(VIVID[idx % len(VIVID)])

    @field_validator("particles", mode="before")
    @classmethod
    def _part(cls, v):
        v = _s(v, "spark")
        return v if v in ("spark", "coin", "conf") else "spark"

    @field_validator("vo", mode="before")
    @classmethod
    def _vo(cls, v):
        return _s(v, "Что если?", 200)

    @field_validator("stickers", mode="before")
    @classmethod
    def _stk(cls, v):
        return (v if isinstance(v, list) else [])[:2]

    @field_validator("actors", mode="before")
    @classmethod
    def _act(cls, v):
        if not isinstance(v, list):
            return []
        # выбрасываем мусор: строки/None вместо объектов
        return [a for a in v if isinstance(a, dict)]

    @field_validator("punch", mode="before")
    @classmethod
    def _punch(cls, v):
        try:
            v = float(v)
            return v if v > 0 else None
        except (TypeError, ValueError):
            return None

    @field_validator("badge", mode="before")
    @classmethod
    def _bd(cls, v):
        return _s(v, "", 24)

    @field_validator("events", mode="before")
    @classmethod
    def _ev(cls, v):
        return [e for e in v if isinstance(e, dict)] if isinstance(v, list) else []

    @field_validator("scene_bg", mode="before")
    @classmethod
    def _sbg(cls, v):
        v = _s(v, "none")
        return v if v in ("none", "kitchen", "street", "night", "space", "forest", "sea", "office") else "none"


class Script(BaseModel):
    title: str = "ЧТО ЕСЛИ?"
    format: str = "what_if"
    episode: int | None = None
    series_label: str | None = None
    summary: str = ""
    scenes: conlist(Scene, min_length=1, max_length=8)

    @field_validator("title", mode="before")
    @classmethod
    def _ti(cls, v):
        return _s(v, "ЧТО ЕСЛИ?", 80)

    @field_validator("series_label", mode="before")
    @classmethod
    def _sl(cls, v):
        return _s(v, "", 28) or None

    @field_validator("summary", mode="before")
    @classmethod
    def _sm(cls, v):
        return _s(v, "", 240)

    @field_validator("scenes", mode="before")
    @classmethod
    def _sc(cls, v):
        if not isinstance(v, list):
            raise ValueError("scenes не список")
        return v[:8]

    def model_post_init(self, __context):
        for i, sc in enumerate(self.scenes):
            if any(_washed(c) for c in sc.bg):
                sc.bg = list(VIVID[i % len(VIVID)])


SPRITE_DOC = """SPRITE-каталог (sprite, назначение, типичные x/y/s):
guy       — парень;                              x .3-.7, y .62, s 1
cat       — кот (tie=true для начальника);       x .6-.8, y .70, s 1
phone     — телефон с чатом chat=[...];          x .5, y .45, s 1
laptop    — ноутбук с checks=[...];              x .5, y .55, s 1
bowl      — миска еды;                            x .2, y .75, s 1
cup       — кружка;                               x .15, y .62, s 1
plate     — табличка с text=;                     x .6, y .78, s 1
desk      — стол (широкий);                       x .5, y .68, s 1
zombie    — зомби;                                 x .2-.8, y .66, s 1
building  — дом с окнами;                          x .2/.8, y .55, s 1
moon      — луна;                                  x .75, y .2, s 1
barricade — баррикада;                             x .5, y .72, s 1
tree      — дерево;                                x .2/.8, y .65, s 1
cloud     — облако;                                x .3-.7, y .15, s 1
car       — машина;                                x .5, y .75, s 1
house     — дом;                                   x .5, y .65, s 1
sun       — солнце;                                x .75, y .2, s 1
star      — звезда;                                x .3-.7, y .1-.3, s .5
flower    — цветок;                                x .2-.8, y .75, s .8
gift      — подарок;                               x .5, y .7, s 1
book      — книга;                                 x .3-.7, y .6, s .8
ball      — мяч;                                   x .3-.7, y .8, s .8
cake      — торт;                                  x .5, y .7, s 1
crown     — корона;                                x .5, y .25, s 1
lightning — молния;                                x .3-.7, y .3, s 1
heart     — сердце;                                x .3-.7, y .3, s 1
clock     — часы;                                  x .75, y .25, s 1
money     — деньги;                                x .5, y .7, s 1
key       — ключ;                                  x .5, y .65, s 1
door      — дверь;                                 x .5, y .65, s 1
window    — окно;                                  x .3-.7, y .5, s 1
rocket    — ракета;                               x .5, y .5, s 1
robot     — робот;                                x .5, y .6, s 1
robot     — робот;                                x .5, y .6, s 1
robot     — робот;                                x .5, y .6, s 1
chat      — панель Claude-чата;                   x .5, y .45, s 1
code      — код-блок;                             x .5, y .4, s 1
wave      — панель озвучки с waveform;            x .5, y .45, s 1
card      — телефонная карточка-превью;           x .3/.7, y .45, s 1"""