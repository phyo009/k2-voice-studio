"""
K2 Studio — Kakashi AI Voice Studio
Myanmar AI TTS & Subtitle Generator
No sidebar — all settings inline on the main page.
"""

import streamlit as st
import asyncio
import edge_tts
import os
import json
import re
import time
import shutil
import tempfile
import base64
from datetime import datetime
from pathlib import Path
import concurrent.futures

# ── Paths ─────────────────────────────────────────────────────────────────────
_DIR = Path(__file__).parent
HISTORY_DIR = _DIR / "history"
HISTORY_FILE = HISTORY_DIR / "history.json"
MAX_CHARS = 10_000
MAX_HISTORY = 5


def _b64(p: Path) -> str:
    try:
        return base64.b64encode(p.read_bytes()).decode()
    except Exception:
        return ""


_KAKASHI = _b64(_DIR / "kakashi.jpg")

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="K2 Studio – Kakashi AI Voice",
    page_icon="👁️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;600;700&family=Share+Tech+Mono&display=swap');

html, body, [data-testid="stApp"] {
    background: #000 !important;
    color: #E8E8E8 !important;
}
[data-testid="stAppViewContainer"] {
    background: linear-gradient(160deg, #000 0%, #0A1428 45%, #0D1F3C 72%, #000 100%) !important;
}
[data-testid="stAppViewContainer"]::before {
    content: '';
    position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background:
        radial-gradient(ellipse 600px 400px at 10% 15%, rgba(10,20,40,.7) 0%, transparent 60%),
        radial-gradient(ellipse 500px 350px at 88% 85%, rgba(14,30,60,.5) 0%, transparent 60%),
        radial-gradient(ellipse 1px 100px at 20% 50%, rgba(255,215,0,.06) 0%, transparent 100%),
        radial-gradient(ellipse 1px 80px  at 80% 30%, rgba(30,58,138,.25) 0%, transparent 100%);
    animation: bg-pulse 8s ease-in-out infinite alternate;
}
@keyframes bg-pulse { 0%{opacity:.5} 100%{opacity:1} }

/* ── Header ── */
.k2-header { text-align: center; padding: 2rem 1rem 1.2rem; position: relative; z-index: 2; }
.k2-logo-wrap { display: inline-block; position: relative; width: 150px; margin: 0 auto .85rem; }
.k2-logo-img {
    width: 150px; height: 200px; object-fit: cover; object-position: top center;
    border-radius: 12px; border: 2px solid rgba(255,215,0,.55); display: block;
    animation: kglow 4s ease-in-out infinite alternate;
    box-shadow: 0 0 25px rgba(255,215,0,.3), 0 0 60px rgba(30,58,138,.45), 0 8px 40px rgba(0,0,0,.85);
}
.k2-logo-wrap::before, .k2-logo-wrap::after {
    content: ''; position: absolute; width: 12px; height: 12px;
    border-color: #FFD700; border-style: solid; opacity: .75;
}
.k2-logo-wrap::before { top:-3px; left:-3px;  border-width:2px 0 0 2px; border-radius:3px 0 0 0; }
.k2-logo-wrap::after  { bottom:-3px; right:-3px; border-width:0 2px 2px 0; border-radius:0 0 3px 0; }
@keyframes kglow {
    0%  { box-shadow: 0 0 18px rgba(255,215,0,.2), 0 0 55px rgba(30,58,138,.4), 0 8px 40px rgba(0,0,0,.8); }
    100%{ box-shadow: 0 0 42px rgba(255,215,0,.65), 0 0 95px rgba(30,58,138,.7), 0 8px 50px rgba(0,0,0,.9); }
}
.k2-title {
    font-family: 'Orbitron', monospace !important;
    font-size: 2.1rem !important; font-weight: 900 !important;
    background: linear-gradient(90deg, #FFD700, #FFAA00 35%, #FFD700 70%, #FFF8DC);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;
    letter-spacing: 2px; line-height: 1.15;
    animation: tglow 3s ease-in-out infinite alternate;
}
@keyframes tglow {
    0%  { filter: drop-shadow(0 0 6px rgba(255,215,0,.5)); }
    100%{ filter: drop-shadow(0 0 20px rgba(255,215,0,1)); }
}
.k2-subtitle { font-family:'Rajdhani',sans-serif; font-size:.98rem; color:#8BA8D4; letter-spacing:4px; text-transform:uppercase; margin-top:.2rem; }
.k2-tagline  { font-family:'Share Tech Mono',monospace; font-size:.8rem; color:rgba(255,215,0,.42); letter-spacing:1px; margin-top:.2rem; }
.k2-divider  {
    height: 1px; margin: .8rem 0 1.6rem; opacity: .5;
    background: linear-gradient(90deg, transparent, #FFD700 28%, #FFAA00 50%, #FFD700 72%, transparent);
    animation: dpulse 4s ease-in-out infinite alternate;
}
@keyframes dpulse { 0%{opacity:.18} 100%{opacity:.65} }

/* ── Section label ── */
.sec-lbl {
    font-family: 'Orbitron', monospace;
    font-size: .66rem; color: #FFD700;
    letter-spacing: 3px; text-transform: uppercase;
    margin-bottom: .45rem; opacity: .88;
}

/* ── Settings panel ── */
.settings-panel {
    background: linear-gradient(135deg, rgba(6,14,28,.95), rgba(10,24,50,.9));
    border: 1px solid rgba(255,215,0,.25);
    border-radius: 12px; padding: 1.4rem 1.5rem 1.2rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 4px 30px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,215,0,.08);
    position: relative; overflow: hidden;
}
.settings-panel::after {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(255,215,0,.4), transparent);
}
.setting-heading {
    font-family: 'Orbitron', monospace;
    font-size: .63rem; font-weight: 700;
    color: #FFD700; letter-spacing: 3px; text-transform: uppercase;
    border-left: 3px solid #FFD700; padding-left: .5rem;
    margin: .5rem 0 .25rem;
}
.sl-val {
    display: inline-block;
    background: rgba(255,215,0,.1); border: 1px solid rgba(255,215,0,.28);
    border-radius: 4px; padding: 2px 9px;
    font-family: 'Share Tech Mono', monospace; font-size: .73rem;
    color: #FFD700; margin-top: .1rem;
}
.cfg-row {
    background: rgba(4,9,18,.85); border: 1px solid rgba(255,215,0,.18);
    border-radius: 7px; padding: .6rem 1rem;
    font-family: 'Share Tech Mono', monospace; font-size: .7rem; line-height: 1.9;
    margin-top: .6rem;
}

/* ── Expander ── */
.streamlit-expanderHeader {
    background: rgba(6,14,28,.9) !important;
    border: 1px solid rgba(255,215,0,.22) !important;
    border-radius: 8px !important;
    color: #FFD700 !important;
    font-family: 'Orbitron', monospace !important;
    font-size: .68rem !important; letter-spacing: 2px !important;
}
.streamlit-expanderContent {
    background: rgba(4,9,18,.88) !important;
    border: 1px solid rgba(255,215,0,.14) !important;
    border-top: none !important;
    border-radius: 0 0 8px 8px !important;
}

/* ── Textarea ── */
.stTextArea textarea {
    background: rgba(5,12,26,.93) !important;
    border: 1px solid rgba(255,215,0,.3) !important;
    border-radius: 8px !important; color: #E8E8E8 !important;
    font-family: 'Rajdhani', sans-serif !important;
    font-size: 1.05rem !important; line-height: 1.75 !important; padding: 14px !important;
}
.stTextArea textarea:focus {
    border-color: rgba(255,215,0,.68) !important;
    box-shadow: 0 0 16px rgba(255,215,0,.12) !important; outline: none !important;
}
.stTextArea textarea::placeholder { color: rgba(200,200,200,.2) !important; }

/* ── Char counter ── */
.char-ctr { font-family: 'Share Tech Mono', monospace; font-size: .77rem; }
.c-ok{color:#4ADE80} .c-warn{color:#FACC15} .c-bad{color:#F87171}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #0A1428, #1E3A8A) !important;
    border: 1px solid rgba(255,215,0,.5) !important; color: #FFD700 !important;
    font-family: 'Orbitron', monospace !important;
    font-size: .7rem !important; font-weight: 700 !important;
    letter-spacing: 2px !important; border-radius: 6px !important;
    width: 100% !important; text-transform: uppercase !important;
    transition: all .25s ease !important;
}
.stButton > button:hover {
    background: linear-gradient(135deg, #1E3A8A, #2563EB) !important;
    border-color: #FFD700 !important; color: #fff !important;
    box-shadow: 0 0 18px rgba(255,215,0,.4) !important; transform: translateY(-1px) !important;
}

/* ── Selectbox ── */
.stSelectbox > div > div {
    background: rgba(6,14,28,.92) !important;
    border: 1px solid rgba(255,215,0,.3) !important;
    color: #E8E8E8 !important; border-radius: 6px !important;
}

/* ── Radio ── */
.stRadio > div { gap: .35rem !important; }
.stRadio label span { color: #A8C0DC !important; font-family: 'Rajdhani', sans-serif !important; }

/* ── Progress ── */
.stProgress > div > div > div { background: linear-gradient(90deg,#FFD700,#FFAA00) !important; }

/* ── Audio ── */
.stAudio > audio { border-radius: 8px !important; width: 100% !important; }

/* ── Alert ── */
.stAlert { background: rgba(6,14,28,.85) !important; border-left: 3px solid #FFD700 !important; border-radius: 6px !important; }

/* ── Metric ── */
[data-testid="metric-container"] {
    background: rgba(6,14,28,.7) !important;
    border: 1px solid rgba(255,215,0,.2) !important;
    border-radius: 8px !important; padding: .85rem !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #FFD700 !important; font-family: 'Orbitron', monospace !important;
}

/* ── Output card ── */
.out-card {
    background: linear-gradient(135deg, rgba(6,14,28,.94), rgba(10,24,50,.88));
    border: 1px solid rgba(255,215,0,.22); border-radius: 10px;
    padding: 1.25rem; margin-bottom: 1rem;
    box-shadow: 0 4px 28px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,215,0,.07);
    position: relative; overflow: hidden;
}
.out-card::after {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(255,215,0,.32), transparent);
}
.out-lbl { font-family:'Orbitron',monospace; font-size:.64rem; color:#FFD700; letter-spacing:2px; margin-bottom:.5rem; }

/* ── SRT box ── */
.srt-box {
    background: rgba(3,7,16,.95); border: 1px solid rgba(255,215,0,.15); border-radius: 8px;
    padding: .85rem; font-family: 'Share Tech Mono', monospace; font-size: .73rem; color: #7A9ABF;
    max-height: 200px; overflow-y: auto; line-height: 1.85; white-space: pre-wrap;
}

/* ── History expander ── */
.hist-item {
    background: rgba(6,14,28,.7); border: 1px solid rgba(255,215,0,.14);
    border-radius: 8px; padding: .9rem 1rem; margin-bottom: .6rem;
}

/* ── Scrollbar ── */
::-webkit-scrollbar{width:5px} ::-webkit-scrollbar-track{background:#040810}
::-webkit-scrollbar-thumb{background:linear-gradient(#FFD700,#FFAA00);border-radius:3px}

/* ── Lightning edges ── */
.lt{position:fixed;top:15%;width:2px;height:70%;pointer-events:none;z-index:1;animation:lf 6s ease-in-out infinite}
.lt-l{left:4px;background:linear-gradient(180deg,transparent,rgba(255,215,0,.09),rgba(30,58,138,.22),transparent)}
.lt-r{right:4px;background:linear-gradient(180deg,transparent,rgba(30,58,138,.22),rgba(255,215,0,.09),transparent)}
@keyframes lf{0%,88%,100%{opacity:.18}8%,82%{opacity:.6}15%,75%{opacity:.04}50%{opacity:.4}}

#MainMenu, footer, header { visibility: hidden; }
</style>
<div class="lt lt-l"></div><div class="lt lt-r"></div>
""",
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ══════════════════════════════════════════════════════════════════════════════
VOICES = {
    "🎀  Nilar — Female  (NilarNeural)": "my-MM-NilarNeural",
    "⚡  Thiha — Male    (ThihaNeural)": "my-MM-ThihaNeural",
}
PREVIEW_TEXT = "မင်္ဂလာပါ၊ ဤသည် K2 Studio မှ အသံနမူနာဖြစ်သည်။"
QUOTES = [
    "Those who break rules are trash, but those who abandon comrades are worse.",
    "I'm always late, but I never give up.",
    "The people hardest to love are those who need it most.",
    "Forget revenge. The fate of those who seek it is grim.",
    "There's no shortcut to becoming a great ninja.",
    "I won't let my comrades die. I'll protect you with my life.",
    "No matter how deep the night, it always turns to day eventually.",
]


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def load_history():
    try:
        if HISTORY_FILE.exists():
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return []


def save_history(h):
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(
        json.dumps(h, ensure_ascii=False, indent=2), encoding="utf-8"
    )


CHUNK_SIZE = 1800  # max chars per edge-tts call (well within safe limits)


def _split_at_boundaries(text: str) -> list[str]:
    """Split text into individual sentences at Myanmar + Latin punctuation."""
    raw = re.split(r"(?<=[။၊!?.])\s+", text.strip())
    out: list[str] = []
    for part in raw:
        part = part.strip()
        if not part:
            continue
        # Hard-break any sentence still longer than CHUNK_SIZE chars
        while len(part) > CHUNK_SIZE:
            # prefer a space boundary; fall back to hard cut
            cut = part[:CHUNK_SIZE].rfind(" ")
            cut = cut if cut > CHUNK_SIZE // 3 else CHUNK_SIZE
            out.append(part[:cut].strip())
            part = part[cut:].strip()
        if part:
            out.append(part)
    return out or [text.strip()]


def build_chunks(text: str) -> list[str]:
    """
    Group individual sentences into chunks of ≤ CHUNK_SIZE characters each.
    Fewer, larger chunks  →  fewer edge-tts API calls  →  faster + more reliable.
    """
    sentences = _split_at_boundaries(text)
    chunks: list[str] = []
    current = ""
    for sent in sentences:
        sep = " " if current else ""
        if len(current) + len(sep) + len(sent) <= CHUNK_SIZE:
            current += sep + sent
        else:
            if current:
                chunks.append(current)
            current = sent
    if current:
        chunks.append(current)
    return chunks or [text.strip()]


def rate_str(v: float) -> str:
    pct = int((v - 1.0) * 100)
    return f"+{pct}%" if pct >= 0 else f"{pct}%"


def pitch_str(v: int) -> str:
    hz = v * 10
    return f"+{hz}Hz" if hz >= 0 else f"{hz}Hz"


def fmt_ts(ms: float) -> str:
    ms = max(0, int(ms))
    mmm = ms % 1000
    ms //= 1000
    ss = ms % 60
    ms //= 60
    mm = ms % 60
    hh = ms // 60
    return f"{hh:02d}:{mm:02d}:{ss:02d},{mmm:03d}"


def audio_dur_ms(path: str) -> int:
    try:
        from pydub import AudioSegment

        return len(AudioSegment.from_mp3(path))
    except Exception:
        return 3000


def run_async(coro):
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


MAX_RETRIES = 3  # per-chunk retry attempts on network failure
RETRY_DELAY = 1.5  # seconds between retries (doubles each attempt)
CHUNK_GAP_MS = 400  # silence gap between audio chunks (ms)


# ── edge-tts v7 generators ────────────────────────────────────────────────────
async def _gen_with_sub(text: str, voice: str, rate: str, pitch: str, out: str) -> str:
    """
    Stream audio + collect WordBoundary events for SubMaker.
    boundary='WordBoundary' is required — the default 'SentenceBoundary'
    emits zero WB events, leaving SubMaker empty and producing no SRT.
    """
    comm = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    sub = edge_tts.SubMaker()
    audio_ok = False
    with open(out, "wb") as fh:
        async for c in comm.stream():
            if c["type"] == "audio":
                fh.write(c["data"])
                audio_ok = True
            elif c["type"] == "WordBoundary":
                sub.feed(c)
    if not audio_ok:
        raise RuntimeError(
            f"No audio received from edge-tts. "
            f"voice={voice}  rate={rate}  pitch={pitch}\n"
            "Check your internet connection."
        )
    return sub.get_srt()


async def _gen_audio(text: str, voice: str, rate: str, pitch: str, out: str) -> None:
    """Stream audio only (no subtitle tracking)."""
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    audio_ok = False
    with open(out, "wb") as fh:
        async for c in comm.stream():
            if c["type"] == "audio":
                fh.write(c["data"])
                audio_ok = True
    if not audio_ok:
        raise RuntimeError(
            f"No audio received from edge-tts. "
            f"voice={voice}  rate={rate}  pitch={pitch}\n"
            "Check your internet connection."
        )


def run_chunk_with_retry(
    chunk: str,
    voice: str,
    r: str,
    p: str,
    fp: str,
    want_srt: bool,
    use_sub: bool,
) -> str:
    """
    Generate one chunk with up to MAX_RETRIES attempts + exponential backoff.
    Returns the SRT string (may be empty) or raises on final failure.
    """
    last_err: Exception | None = None
    delay = RETRY_DELAY
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            if os.path.exists(fp):
                os.remove(fp)
            if want_srt and use_sub:
                return run_async(_gen_with_sub(chunk, voice, r, p, fp))
            else:
                run_async(_gen_audio(chunk, voice, r, p, fp))
                return ""
        except Exception as e:
            last_err = e
            if attempt < MAX_RETRIES:
                time.sleep(delay)
                delay *= 2
    raise last_err  # type: ignore[misc]


# ── SRT helpers ───────────────────────────────────────────────────────────────
_TS = re.compile(r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})")


def _ts_ms(ts):
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600000 + int(m) * 60000 + int(s) * 1000 + int(ms)


def offset_srt(srt, delta):
    if not srt.strip() or delta == 0:
        return srt

    def _r(m):
        return f"{fmt_ts(_ts_ms(m.group(1)) + delta)} --> {fmt_ts(_ts_ms(m.group(2)) + delta)}"

    return _TS.sub(_r, srt)


def merge_srt(parts):
    joined = "\n\n".join(p for p in parts if p.strip())
    n = [0]

    def _num(m):
        n[0] += 1
        return str(n[0])

    return re.sub(r"(?m)^\d+$", _num, joined)


def fallback_srt(sentences, durs):
    out, t = [], 0
    for i, (s, d) in enumerate(zip(sentences, durs), 1):
        out.append(f"{i}\n{fmt_ts(t)} --> {fmt_ts(t + d)}\n{s}\n")
        t += d + 50
    return "\n".join(out)


# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
for k, v in {
    "history": load_history(),
    "audio_bytes": None,
    "srt_text": None,
    "preview_bytes": None,
    "preview_voice": None,
    "last_gen": None,  # dict: dur_s, size_kb, chunks, chars, srt_cues
}.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ══════════════════════════════════════════════════════════════════════════════
# ① HEADER
# ══════════════════════════════════════════════════════════════════════════════
_logo_html = (
    f'<img class="k2-logo-img" src="data:image/jpeg;base64,{_KAKASHI}" alt="Kakashi">'
    if _KAKASHI
    else '<div style="font-size:72px;line-height:1;">👁️</div>'
)
st.markdown(
    f"""
<div class="k2-header">
    <div class="k2-logo-wrap">{_logo_html}</div>
    <div class="k2-title">K2 STUDIO</div>
    <div class="k2-subtitle">Kakashi AI Voice Studio</div>
    <div class="k2-tagline">Myanmar AI TTS &amp; Subtitle Generator</div>
</div>
<div class="k2-divider"></div>
""",
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════════════
# ② SETTINGS  (expandable panel — open by default)
# ══════════════════════════════════════════════════════════════════════════════
with st.expander("⚙  SETTINGS — Voice · Speed · Pitch · SRT Mode", expanded=True):
    # Row 1: Voice + SRT Mode
    col_v, col_srt = st.columns([3, 2], gap="large")

    with col_v:
        st.markdown(
            '<div class="setting-heading">🎙 Voice Model</div>', unsafe_allow_html=True
        )
        voice_label = st.selectbox(
            "Voice",
            list(VOICES.keys()),
            label_visibility="collapsed",
            key="sel_voice",
        )
        selected_voice = VOICES[voice_label]
        voice_short = selected_voice.split("-")[2]

    with col_srt:
        st.markdown(
            '<div class="setting-heading">📄 SRT Mode</div>', unsafe_allow_html=True
        )
        srt_mode = st.radio(
            "SRT Mode",
            ["🎯 SubMaker  (word-boundary)", "📏 Proportional  (fast)"],
            index=0,
            label_visibility="collapsed",
            key="srt_mode",
        )
        use_sub = srt_mode.startswith("🎯")

    st.markdown("<div style='margin-top:.6rem;'></div>", unsafe_allow_html=True)

    # Row 2: Speed + Pitch
    col_spd, col_pit = st.columns(2, gap="large")

    with col_spd:
        st.markdown(
            '<div class="setting-heading">⚡ Speed</div>', unsafe_allow_html=True
        )
        speed = st.slider(
            "Speed",
            0.5,
            2.0,
            1.0,
            0.05,
            label_visibility="collapsed",
            key="spd",
        )
        st.markdown(
            f'<div class="sl-val">Speed: {speed:.2f}×  →  {rate_str(speed)}</div>',
            unsafe_allow_html=True,
        )

    with col_pit:
        st.markdown(
            '<div class="setting-heading">🎵 Pitch</div>', unsafe_allow_html=True
        )
        pitch = st.slider(
            "Pitch",
            -10,
            10,
            0,
            1,
            label_visibility="collapsed",
            key="pth",
        )
        plbl = "Normal" if pitch == 0 else ("↑ Higher" if pitch > 0 else "↓ Lower")
        st.markdown(
            f'<div class="sl-val">Pitch: {pitch:+d} st  →  {pitch_str(pitch)}  ({plbl})</div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-top:.8rem;'></div>", unsafe_allow_html=True)

    # Row 3: Voice Preview + active config
    col_prev, col_cfg = st.columns([2, 3], gap="large")

    with col_prev:
        st.markdown(
            '<div class="setting-heading">▶ Voice Preview</div>', unsafe_allow_html=True
        )
        if st.button("▶  Preview Voice", use_container_width=True, key="btn_prev"):
            with st.spinner("Generating sample…"):
                try:
                    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
                    tmp.close()
                    run_async(
                        _gen_audio(
                            PREVIEW_TEXT,
                            selected_voice,
                            rate_str(speed),
                            pitch_str(pitch),
                            tmp.name,
                        )
                    )
                    st.session_state.preview_bytes = Path(tmp.name).read_bytes()
                    st.session_state.preview_voice = voice_label
                    os.unlink(tmp.name)
                except Exception as e:
                    st.error(f"Preview error: {e}")

        if st.session_state.preview_bytes:
            st.markdown(
                f'<div style="font-family:Share Tech Mono,monospace;font-size:.63rem;'
                f'color:rgba(255,215,0,.5);margin:.2rem 0 .1rem;">'
                f"🔈 {st.session_state.preview_voice}</div>",
                unsafe_allow_html=True,
            )
            st.audio(st.session_state.preview_bytes, format="audio/mp3")

    with col_cfg:
        st.markdown(
            '<div class="setting-heading">📋 Active Config</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
        <div class="cfg-row">
            <div style="color:#5A7898;">Voice &nbsp;<span style="color:#DDE4EE;">{selected_voice}</span></div>
            <div style="color:#5A7898;">Speed &nbsp;<span style="color:#DDE4EE;">{speed:.2f}×  {rate_str(speed)}</span></div>
            <div style="color:#5A7898;">Pitch &nbsp;<span style="color:#DDE4EE;">{pitch:+d} st  {pitch_str(pitch)}</span></div>
            <div style="color:#5A7898;">SRT   &nbsp;<span style="color:#DDE4EE;">{"SubMaker + WordBoundary" if use_sub else "Proportional"}</span></div>
        </div>
        """,
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
# ③ TEXT INPUT
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(
    '<div class="sec-lbl" style="margin-top:1.2rem;">📝 Myanmar Text Input</div>',
    unsafe_allow_html=True,
)

uploaded = st.file_uploader(
    "Upload .txt (optional)", type=["txt"], label_visibility="collapsed"
)
prefill = ""
if uploaded:
    try:
        prefill = uploaded.read().decode("utf-8")
        if len(prefill) > MAX_CHARS:
            st.warning(f"File truncated to {MAX_CHARS:,} characters.")
            prefill = prefill[:MAX_CHARS]
    except Exception:
        st.error("Cannot read file — please use UTF-8 encoding.")

text_input = st.text_area(
    "Myanmar text",
    value=prefill,
    height=280,
    max_chars=MAX_CHARS,
    placeholder=(
        "ဤနေရာတွင် မြန်မာဘာသာဖြင့် စာသားများ ထည့်သွင်းပါ…\n\n"
        "Paste your Myanmar (Burmese) text here.\n"
        "Up to 10,000 characters supported."
    ),
    label_visibility="collapsed",
)

# Character counter + progress bar
n = len(text_input)
pct = n / MAX_CHARS
cls = "c-ok" if pct < 0.70 else ("c-warn" if pct < 0.90 else "c-bad")
nch = len(build_chunks(text_input)) if text_input.strip() else 0
bar_col = "#4ADE80" if pct < 0.7 else ("#FACC15" if pct < 0.9 else "#F87171")
st.markdown(
    f'<div class="char-ctr" style="display:flex;gap:.8rem;align-items:center;margin-top:.25rem;">'
    f'  <span class="{cls}" style="font-size:.9rem;font-weight:700;">{n:,}</span>'
    f'  <span style="color:#3A4F6A;">/ {MAX_CHARS:,} chars</span>'
    f'  <span style="color:#253040;">·</span>'
    f'  <span style="color:#4A6282;">{pct * 100:.1f}%</span>'
    f'  <span style="color:#253040;">·</span>'
    f'  <span style="color:#4A6282;">{nch} chunk{"s" if nch != 1 else ""}</span>'
    f"</div>"
    f'<div style="height:3px;background:rgba(255,255,255,.05);border-radius:2px;margin:.3rem 0 1.1rem;">'
    f'  <div style="height:3px;width:{min(pct * 100, 100):.1f}%;background:{bar_col};border-radius:2px;"></div>'
    f"</div>",
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════════════
# ④ GENERATE BUTTONS
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="sec-lbl">⚡ Generate</div>', unsafe_allow_html=True)
b1, b2, b3 = st.columns(3, gap="small")
with b1:
    btn_audio = st.button("🔊  Audio", use_container_width=True, key="b_aud")
with b2:
    btn_srt = st.button("📄  SRT", use_container_width=True, key="b_srt")
with b3:
    btn_both = st.button("✨  Both", use_container_width=True, key="b_both")


# ── Core generation ───────────────────────────────────────────────────────────
def do_generate(want_audio: bool, want_srt: bool):
    txt = text_input.strip()
    if not txt:
        st.error("⚠️ Please enter some Myanmar text first.")
        return
    if len(txt) > MAX_CHARS:
        st.error(f"⚠️ Text too long ({len(txt):,} chars). Maximum is {MAX_CHARS:,}.")
        return

    chunks = build_chunks(txt)
    r = rate_str(speed)
    p = pitch_str(pitch)
    tmpdir = tempfile.mkdtemp()
    prog = st.progress(0, text="Initializing…")
    stat = st.empty()

    try:
        paths: list[str] = []
        durs: list[int] = []
        srt_parts: list[str] = []
        N = len(chunks)

        for i, chunk in enumerate(chunks):
            prog.progress(
                i / N,
                text=f"Generating chunk {i + 1} of {N}  ({len(chunk):,} chars)  ·  {voice_short}  {r}  {p}",
            )
            stat.markdown(
                f'<div style="font-family:Share Tech Mono,monospace;font-size:.68rem;'
                f'color:#4A6282;padding:.2rem 0;">→ {chunk[:90].replace(chr(10), " ")}'
                f"{'…' if len(chunk) > 90 else ''}</div>",
                unsafe_allow_html=True,
            )
            fp = os.path.join(tmpdir, f"c{i:04d}.mp3")

            try:
                chunk_srt = run_chunk_with_retry(
                    chunk,
                    selected_voice,
                    r,
                    p,
                    fp,
                    want_srt,
                    use_sub,
                )
                srt_parts.append(chunk_srt)
            except Exception as chunk_err:
                raise RuntimeError(
                    f"Chunk {i + 1} of {N} failed after {MAX_RETRIES} attempts.\n\n"
                    f"**Error:** {chunk_err}\n\n"
                    f"**Params:** voice=`{selected_voice}`  rate=`{r}`  pitch=`{p}`\n\n"
                    f"**Text preview:** {chunk[:120]}\n\n"
                    "💡 Try: check your internet · use default speed & pitch · split into shorter passages."
                ) from chunk_err

            if not os.path.exists(fp) or os.path.getsize(fp) == 0:
                raise RuntimeError(
                    f"Chunk {i + 1} of {N} produced an empty audio file — "
                    f"voice={selected_voice}  rate={r}  pitch={p}"
                )
            paths.append(fp)
            durs.append(audio_dur_ms(fp))

        prog.progress(
            0.92, text=f"Assembling {N} chunk{'s' if N > 1 else ''} with pydub…"
        )
        stat.empty()

        # ── Merge audio ──────────────────────────────────────────────────────
        audio_bytes: bytes | None = None
        if want_audio:
            if len(paths) == 1:
                audio_bytes = Path(paths[0]).read_bytes()
            else:
                try:
                    from pydub import AudioSegment

                    combined = AudioSegment.empty()
                    gap = AudioSegment.silent(duration=CHUNK_GAP_MS)
                    for j, fp in enumerate(paths):
                        combined += AudioSegment.from_mp3(fp)
                        if j < len(paths) - 1:
                            combined += gap
                    mp3_out = os.path.join(tmpdir, "out.mp3")
                    combined.export(mp3_out, format="mp3", bitrate="128k")
                    audio_bytes = Path(mp3_out).read_bytes()
                except Exception as me:
                    st.warning(
                        f"pydub merge warning: {me} — using raw concatenation fallback."
                    )
                    audio_bytes = b"".join(Path(fp).read_bytes() for fp in paths)

        # ── Build SRT ────────────────────────────────────────────────────────
        srt_text: str | None = None
        if want_srt:
            if use_sub and any(s.strip() for s in srt_parts):
                shifted, t = [], 0
                for s, d in zip(srt_parts, durs):
                    shifted.append(offset_srt(s, t))
                    t += d + CHUNK_GAP_MS
                srt_text = merge_srt(shifted)
            else:
                lines, t = [], 0
                for idx, (ck, d) in enumerate(zip(chunks, durs), 1):
                    lines.append(f"{idx}\n{fmt_ts(t)} --> {fmt_ts(t + d)}\n{ck}\n")
                    t += d + CHUNK_GAP_MS
                srt_text = "\n".join(lines)

        # ── Persist ──────────────────────────────────────────────────────────
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir = HISTORY_DIR / ts
        out_dir.mkdir(parents=True, exist_ok=True)

        total_dur_s = sum(durs) / 1000
        audio_size_kb = len(audio_bytes) // 1024 if audio_bytes else 0
        srt_cues = srt_text.count(" --> ") if srt_text else 0

        entry: dict = {
            "ts": ts,
            "label": datetime.now().strftime("%b %d  %H:%M"),
            "chars": len(txt),
            "voice": selected_voice,
            "rate": r,
            "pitch": p,
            "chunks": N,
            "mode": "SubMaker" if (want_srt and use_sub) else "Proportional",
            "dur_s": round(total_dur_s, 1),
            "size_kb": audio_size_kb,
        }
        if audio_bytes:
            ap = str(out_dir / "audio.mp3")
            Path(ap).write_bytes(audio_bytes)
            st.session_state.audio_bytes = audio_bytes
            entry["audio"] = ap
        if srt_text:
            sp = str(out_dir / "subs.srt")
            Path(sp).write_text(srt_text, encoding="utf-8")
            st.session_state.srt_text = srt_text
            entry["srt"] = sp

        st.session_state.last_gen = {
            "dur_s": total_dur_s,
            "size_kb": audio_size_kb,
            "chunks": N,
            "chars": len(txt),
            "srt_cues": srt_cues,
            "voice": selected_voice,
            "rate": r,
            "pitch": p,
        }
        st.session_state.history = ([entry] + st.session_state.history)[:MAX_HISTORY]
        save_history(st.session_state.history)

        prog.progress(
            1.0,
            text=(
                f"✅ Done!  {N} chunk{'s' if N > 1 else ''}  ·  "
                f"{total_dur_s:.1f}s audio  ·  {audio_size_kb} KB"
            ),
        )
        time.sleep(0.8)
        prog.empty()

    except Exception as e:
        prog.empty()
        stat.empty()
        st.error(
            f"❌ Generation failed\n\n"
            f"**Error:** {e}\n\n"
            f"**Params:** voice=`{selected_voice}`  rate=`{r}`  pitch=`{p}`"
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if btn_audio:
    do_generate(True, False)
    st.rerun()
if btn_srt:
    do_generate(False, True)
    st.rerun()
if btn_both:
    do_generate(True, True)
    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# ⑤ OUTPUT
# ══════════════════════════════════════════════════════════════════════════════
audio_b = st.session_state.audio_bytes
srt_t = st.session_state.srt_text
lg = st.session_state.last_gen  # stats from most recent generation

# ── Success banner ────────────────────────────────────────────────────────────
if lg and (audio_b or srt_t):
    dur_s = lg.get("dur_s", 0)
    size_kb = lg.get("size_kb", 0)
    chunks = lg.get("chunks", 1)
    cues = lg.get("srt_cues", 0)
    has_a = bool(audio_b)
    has_s = bool(srt_t)
    badges = []
    if has_a:
        badges.append(f"🔊 {dur_s:.1f}s MP3  ·  {size_kb} KB")
    if has_s:
        badges.append(f"📄 {cues} subtitle cues")
    badges.append(f"⚡ {chunks} chunk{'s' if chunks != 1 else ''}")
    badge_html = "  <span style='color:rgba(255,215,0,.3);'>·</span>  ".join(badges)
    st.markdown(
        f"""
    <div style="background:linear-gradient(135deg,rgba(6,14,28,.96),rgba(10,30,15,.92));
                border:1px solid rgba(74,222,128,.35);border-radius:10px;
                padding:.85rem 1.2rem;margin:.4rem 0 1rem;
                box-shadow:0 0 20px rgba(74,222,128,.08);">
        <span style="color:#4ADE80;font-family:Orbitron,monospace;font-size:.7rem;
                     font-weight:700;letter-spacing:2px;">✅ GENERATION COMPLETE</span>
        <span style="margin-left:1rem;font-family:Share Tech Mono,monospace;
                     font-size:.72rem;color:#8BA8D4;">{badge_html}</span>
    </div>""",
        unsafe_allow_html=True,
    )

if audio_b or srt_t:
    st.markdown('<div class="sec-lbl">🎧 Output</div>', unsafe_allow_html=True)
    ts_now = datetime.now().strftime("%Y%m%d_%H%M%S")

    out_l, out_r = st.columns(2, gap="medium")

    with out_l:
        if audio_b:
            dur_s = lg.get("dur_s", 0) if lg else 0
            size_kb = lg.get("size_kb", 0) if lg else len(audio_b) // 1024
            st.markdown(
                f'<div class="out-card">'
                f'<div class="out-lbl">🔊 AUDIO'
                f'  <span style="color:#5A8060;font-family:Share Tech Mono,monospace;'
                f'font-size:.57rem;font-weight:normal;"> {dur_s:.1f}s  ·  {size_kb} KB  ·  MP3 128kbps</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
            st.audio(audio_b, format="audio/mp3")
            st.download_button(
                "⬇  Download MP3",
                data=audio_b,
                file_name=f"k2_{ts_now}.mp3",
                mime="audio/mpeg",
                use_container_width=True,
                key="dl_mp3",
            )
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown(
                """
            <div class="out-card" style="text-align:center;padding:2.2rem 1rem;opacity:.32;">
                <div style="font-size:2.2rem;margin-bottom:.4rem;">🎙️</div>
                <div style="font-family:Rajdhani,sans-serif;color:#8BA8D4;font-size:.86rem;">
                    Audio not generated<br>
                    <span style="font-size:.75rem;opacity:.6;">Click 🔊 Audio or ✨ Both</span>
                </div>
            </div>""",
                unsafe_allow_html=True,
            )

    with out_r:
        if srt_t:
            cues = srt_t.count(" --> ")
            srt_kb = len(srt_t.encode("utf-8")) // 1024
            st.markdown(
                f'<div class="out-card">'
                f'<div class="out-lbl">📄 SRT SUBTITLES'
                f'  <span style="color:#5A7898;font-family:Share Tech Mono,monospace;'
                f'font-size:.57rem;font-weight:normal;"> {cues} cues  ·  {srt_kb or "<1"} KB</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
            # text_area lets users select-all and copy easily
            st.text_area(
                "SRT content (select all to copy)",
                value=srt_t,
                height=160,
                label_visibility="collapsed",
                key="srt_display",
            )
            st.download_button(
                "⬇  Download SRT",
                data=srt_t.encode("utf-8"),
                file_name=f"k2_{ts_now}.srt",
                mime="text/plain",
                use_container_width=True,
                key="dl_srt",
            )
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown(
                """
            <div class="out-card" style="text-align:center;padding:2.2rem 1rem;opacity:.32;">
                <div style="font-size:2.2rem;margin-bottom:.4rem;">📄</div>
                <div style="font-family:Rajdhani,sans-serif;color:#8BA8D4;font-size:.86rem;">
                    SRT not generated<br>
                    <span style="font-size:.75rem;opacity:.6;">Click 📄 SRT or ✨ Both</span>
                </div>
            </div>""",
                unsafe_allow_html=True,
            )


# ══════════════════════════════════════════════════════════════════════════════
# ⑥ HISTORY
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="k2-divider"></div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sec-lbl">📜 History — last 5 generations</div>', unsafe_allow_html=True
)

hist = st.session_state.history
if not hist:
    st.markdown(
        """
    <div style="text-align:center;padding:1.4rem;opacity:.28;
                font-family:Share Tech Mono,monospace;font-size:.75rem;color:#8BA8D4;">
        No generations yet — generate some audio to see it here.
    </div>""",
        unsafe_allow_html=True,
    )
else:
    for i, e in enumerate(hist):
        vs = (e.get("voice", "") or "").split("-")[2] if e.get("voice") else "—"
        dur_lbl = f"  ·  {e['dur_s']}s" if e.get("dur_s") else ""
        with st.expander(
            f"[{i + 1}]  {e.get('label', '?')}  ·  {e.get('chars', 0):,} chars  ·  {vs}{dur_lbl}",
            expanded=(i == 0),
        ):
            ma, mb, mc, md = st.columns(4)
            ma.metric("Chars", f"{e.get('chars', 0):,}")
            mb.metric("Duration", f"{e.get('dur_s', '—')}s")
            mc.metric("Voice", vs)
            md.metric("Chunks", e.get("chunks", "—"))

            ap = e.get("audio")
            sp = e.get("srt")

            # Audio playback + download
            if ap and Path(ap).exists():
                raw = Path(ap).read_bytes()
                st.audio(raw, format="audio/mp3")
                ha_col, hs_col = st.columns(2)
                with ha_col:
                    size_kb = len(raw) // 1024
                    st.download_button(
                        f"⬇  MP3  ({size_kb} KB)",
                        data=raw,
                        file_name=f"k2_{e.get('ts', 'x')}.mp3",
                        mime="audio/mpeg",
                        key=f"ha{i}",
                        use_container_width=True,
                    )
            else:
                ha_col, hs_col = st.columns(2)
                with ha_col:
                    st.caption("No audio saved")

            with hs_col:
                if sp and Path(sp).exists():
                    srt_data = Path(sp).read_bytes()
                    st.download_button(
                        f"⬇  SRT  ({len(srt_data) // 1024 or '<1'} KB)",
                        data=srt_data,
                        file_name=f"k2_{e.get('ts', 'x')}.srt",
                        mime="text/plain",
                        key=f"hs{i}",
                        use_container_width=True,
                    )
                else:
                    st.caption("No SRT saved")

# ── Footer ────────────────────────────────────────────────────────────────────
qi = hash(datetime.now().strftime("%H")) % len(QUOTES)
st.markdown(
    f"""
<div style="text-align:center;padding:2rem 0 1rem;margin-top:1.5rem;
            font-family:Share Tech Mono,monospace;font-size:.64rem;
            color:rgba(255,215,0,.25);letter-spacing:2px;
            border-top:1px solid rgba(255,215,0,.07);">
    ⚡ K2 Studio · edge-tts v7 · SubMaker WordBoundary SRT · Kakashi Theme<br>
    <span style="font-style:italic;font-size:.6rem;">"{QUOTES[qi]}" — Kakashi Hatake</span>
</div>""",
    unsafe_allow_html=True,
)
