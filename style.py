"""Premium dark-blue AI theme for My AI Assistant (Streamlit + custom CSS).

All visuals are pure CSS / inline SVG (no external images, no paid services).
HTML builders below return single-line markup on purpose: Streamlit's markdown
parser turns indented or blank-line-separated HTML into code blocks, which is
what makes raw tags show up as text.
"""
import html
import random
from urllib.parse import quote

import streamlit as st

# Palette (kept in sync with the CSS variables below)
BG = "#080D1B"
BG_2 = "#101A2F"
CARD = "#16243D"
BLUE = "#2563EB"
ELECTRIC = "#3B82F6"
CYAN = "#22D3EE"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"


# =====================================================
# INLINE SVG ART (used as CSS background images)
# =====================================================

def _data_uri(svg):
    return "data:image/svg+xml;utf8," + quote(" ".join(svg.split()))


def _logo_svg():
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
        '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{BLUE}"/><stop offset="1" stop-color="{CYAN}"/>'
        '</linearGradient></defs>'
        '<rect width="48" height="48" rx="14" fill="url(#g)"/>'
        '<path d="M24 24V11M24 24L12.5 31M24 24L35.5 31" stroke="#fff" '
        'stroke-width="2" stroke-linecap="round" fill="none"/>'
        '<circle cx="24" cy="24" r="5.5" fill="#fff"/>'
        '<circle cx="24" cy="10" r="3.2" fill="#fff"/>'
        '<circle cx="11.5" cy="31.5" r="3.2" fill="#fff"/>'
        '<circle cx="36.5" cy="31.5" r="3.2" fill="#fff"/></svg>'
    )


def _neural_svg():
    """Glowing neural-network illustration with softly pulsing nodes."""
    rnd = random.Random(11)
    w, h = 900, 1000
    layers, xs = [4, 6, 7, 5], [150, 350, 560, 760]
    nodes = []
    for count, x in zip(layers, xs):
        step = (h * 0.62) / (count - 1)
        nodes.append([
            (x + rnd.uniform(-24, 24), h * 0.19 + i * step + rnd.uniform(-16, 16))
            for i in range(count)
        ])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice">',
        '<defs>'
        f'<linearGradient id="l" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{ELECTRIC}"/>'
        f'<stop offset="1" stop-color="{CYAN}"/></linearGradient>'
        f'<radialGradient id="r"><stop offset="0" stop-color="{CYAN}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
        '<filter id="b" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="5"/></filter>'
        '</defs>',
        f'<circle cx="500" cy="500" r="330" fill="url(#r)" opacity=".5"/>',
    ]
    for radius, opacity in ((150, .22), (235, .14), (330, .08)):
        parts.append(
            f'<circle cx="500" cy="500" r="{radius}" fill="none" stroke="{CYAN}" '
            f'stroke-width="1" opacity="{opacity}" stroke-dasharray="3 9"/>'
        )
    for a, b in zip(nodes, nodes[1:]):
        for (x1, y1) in a:
            for (x2, y2) in b:
                parts.append(
                    f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" '
                    f'stroke="url(#l)" stroke-width="1" opacity="{rnd.uniform(.10, .32):.2f}"/>'
                )
    for layer in nodes:
        for (x, y) in layer:
            r = rnd.uniform(4, 8)
            dur = rnd.uniform(2.4, 5.2)
            colour = CYAN if rnd.random() > .45 else ELECTRIC
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r * 2.4:.1f}" fill="{colour}" opacity=".35" filter="url(#b)"/>')
            parts.append(
                f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{colour}">'
                f'<animate attributeName="opacity" values=".45;1;.45" dur="{dur:.1f}s" repeatCount="indefinite"/></circle>'
            )
    parts.append("</svg>")
    return "".join(parts)


def _orb_svg():
    """Small AI-core orb for the chat welcome screen."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><defs>'
        f'<radialGradient id="o" cx="40%" cy="35%"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        f'<stop offset=".25" stop-color="{CYAN}"/><stop offset=".7" stop-color="{BLUE}"/>'
        f'<stop offset="1" stop-color="{BG}"/></radialGradient></defs>'
        '<circle cx="60" cy="60" r="34" fill="url(#o)"/>'
        f'<g stroke="{CYAN}" stroke-width=".8" fill="none" opacity=".7">'
        '<circle cx="60" cy="60" r="46"/><circle cx="60" cy="60" r="55" stroke-dasharray="2 5"/></g>'
        f'<g fill="{CYAN}"><circle cx="60" cy="14" r="2.6"/><circle cx="106" cy="60" r="2.2"/>'
        '<circle cx="22" cy="92" r="2.2"/></g></svg>'
    )


# =====================================================
# HTML BUILDERS (single-line on purpose)
# =====================================================

def brand_html():
    return (
        '<div class="brand"><div class="logo-mark"></div>'
        '<div class="brand-text">My AI Assistant<small>Ask · Learn · Create</small></div></div>'
    )


def hero_html():
    return (
        '<div class="hero">'
        '<div class="hero-top"><div class="logo-mark"></div><span class="hero-brand">My AI Assistant</span></div>'
        '<div class="hero-bottom">'
        '<div class="hero-badge"><i></i>Powered by local AI</div>'
        '<div class="hero-title">Think faster.<br><span>Build smarter.</span></div>'
        '<p class="hero-sub">Your private AI workspace for learning, coding, research and '
        'document understanding. It runs on your own machine.</p>'
        '<div class="hero-chips"><span>💬 Smart conversations</span><span>📄 PDF summaries</span>'
        '<span>🌐 Web search</span><span>🕘 Chat history</span></div>'
        '</div></div>'
    )


def auth_header_html():
    return (
        '<div class="auth-brand"><div class="logo-mark"></div>'
        '<div><div class="auth-name">My AI Assistant</div>'
        '<div class="auth-tag">Sign in to continue your conversations</div></div></div>'
    )


def welcome_html():
    return (
        '<div class="welcome"><div class="orb"></div>'
        '<div class="welcome-title">Hello! How can I help you today?</div>'
        '<div class="welcome-sub">Ask a question, write code, explore a topic or analyze a document.</div></div>'
    )


def topbar_html(model, pdf_name=None):
    pdf = f'<span class="chip chip-pdf">📄 {html.escape(pdf_name)}</span>' if pdf_name else ""
    return f'<div class="topbar">{pdf}<span class="chip"><i></i>{html.escape(model)} · Gemini</span></div>'


def profile_html(name, email):
    initial = html.escape((name.strip()[:1] or "U").upper())
    return (
        f'<div class="profile"><div class="avatar">{initial}</div>'
        f'<div class="profile-text"><b>{html.escape(name)}</b><span>{html.escape(email)}</span></div></div>'
    )


def pdf_status_html(name, characters):
    return (
        f'<div class="pdf-status">📄 <b>{html.escape(name)}</b><br>'
        f'PDF context is active · {characters:,} characters</div>'
    )


def side_label_html(text):
    return f'<div class="side-label">{html.escape(text)}</div>'


TYPING_HTML = (
    '<div class="typing"><span></span><span></span><span></span><em>Thinking…</em></div>'
)
COMPOSER_NOTE_HTML = (
    '<div class="composer-note">My AI Assistant can make mistakes. Please verify important information.</div>'
)


# =====================================================
# CSS
# =====================================================

BASE_CSS = """
<style>
:root {
  --bg: #080D1B; --bg-2: #101A2F; --card: #16243D;
  --blue: #2563EB; --electric: #3B82F6; --cyan: #22D3EE;
  --text: #F8FAFC; --muted: #94A3B8;
  --line: rgba(148, 163, 184, .16); --line-strong: rgba(59, 130, 246, .45);
  --grad: linear-gradient(110deg, #2563EB 0%, #3B82F6 55%, #22D3EE 130%);
  --glow: 0 0 24px rgba(34, 211, 238, .22);
}

/* ---------- App shell ---------- */
html, body, .stApp, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background-color: var(--bg) !important; color: var(--text);
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, Arial, sans-serif;
}
.stApp {
  background:
    radial-gradient(ellipse at 85% 0%, rgba(37, 99, 235, .20), transparent 40%),
    radial-gradient(ellipse at 0% 100%, rgba(34, 211, 238, .09), transparent 38%),
    linear-gradient(160deg, #0A1226 0%, #080D1B 60%) !important;
}
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { visibility: hidden; }
[data-testid="stMainBlockContainer"], .main .block-container {
  max-width: 1040px; padding: 1.2rem 2rem 1rem !important;
}
h1, h2, h3, h4, h5 { color: var(--text) !important; letter-spacing: -.3px; }
p, li, label, [data-testid="stMarkdownContainer"] { color: var(--text); }
.stCaption, [data-testid="stCaptionContainer"], small { color: var(--muted) !important; }
hr { border-color: var(--line) !important; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: rgba(148, 163, 184, .28); border-radius: 8px; }
::-webkit-scrollbar-track { background: transparent; }

/* ---------- Logo ---------- */
.logo-mark {
  width: 42px; height: 42px; flex: 0 0 42px; border-radius: 13px;
  background: url("__LOGO__") center / cover no-repeat;
  box-shadow: 0 6px 22px rgba(37, 99, 235, .45), 0 0 0 1px rgba(255, 255, 255, .12) inset;
}

/* ---------- Inputs ---------- */
[data-testid="stTextInput"] label p { color: #CBD5E1 !important; font-weight: 600; font-size: .88rem; }
[data-baseweb="input"], [data-baseweb="base-input"] { background: transparent !important; border: none !important; }
[data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {
  background: var(--bg-2) !important; color: var(--text) !important;
  border: 1px solid var(--line-strong) !important; border-radius: 12px !important;
  min-height: 46px; transition: border-color .2s, box-shadow .2s;
}
[data-testid="stTextInput"] input::placeholder, [data-testid="stTextArea"] textarea::placeholder {
  color: var(--muted) !important; opacity: 1 !important;
}
[data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus {
  border-color: var(--cyan) !important; box-shadow: 0 0 0 3px rgba(34, 211, 238, .16) !important; outline: none !important;
}
[data-testid="stTextInput"] button { color: var(--muted) !important; background: transparent !important; }  /* password eye */
[data-testid="stTextInput"] button:hover { color: var(--cyan) !important; }

/* ---------- Buttons ---------- */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
  width: 100%; min-height: 44px; border-radius: 12px; font-weight: 600;
  color: var(--text) !important; background: rgba(22, 36, 61, .7) !important;
  border: 1px solid var(--line) !important; transition: all .2s ease;
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
  border-color: var(--cyan) !important; box-shadow: var(--glow); transform: translateY(-1px);
}
.stButton > button:active, [data-testid="stFormSubmitButton"] > button:active { transform: translateY(0); }
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background: var(--grad) !important; border: 1px solid rgba(255, 255, 255, .18) !important; color: #fff !important;
  box-shadow: 0 8px 24px rgba(37, 99, 235, .35);
}
.stButton > button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover { filter: brightness(1.1); box-shadow: 0 10px 30px rgba(34, 211, 238, .3); }
.stButton > button p, [data-testid="stFormSubmitButton"] button p { color: inherit !important; margin: 0; }

/* ---------- Tabs ---------- */
[data-baseweb="tab-list"] { gap: 6px; background: var(--bg-2); padding: 5px; border-radius: 14px; border: 1px solid var(--line); }
button[data-baseweb="tab"] { height: 40px; border-radius: 10px; background: transparent !important; color: var(--muted) !important; flex: 1; }
button[data-baseweb="tab"][aria-selected="true"] { background: var(--grad) !important; color: #fff !important; }
button[data-baseweb="tab"][aria-selected="true"] p { color: #fff !important; }
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] { display: none !important; }

/* ---------- Alerts, expander, uploader ---------- */
[data-testid="stAlert"] { background: rgba(22, 36, 61, .85) !important; border: 1px solid var(--line-strong); border-radius: 12px; color: var(--text) !important; }
[data-testid="stAlert"] p { color: var(--text) !important; }
[data-testid="stExpander"] { background: var(--bg-2) !important; border: 1px solid var(--line) !important; border-radius: 14px !important; }
[data-testid="stExpander"] summary p { color: var(--text) !important; font-weight: 600; }
[data-testid="stFileUploader"] section, [data-testid="stFileUploaderDropzone"] {
  background: var(--bg-2) !important; border: 1px dashed rgba(34, 211, 238, .5) !important; border-radius: 14px !important;
}
[data-testid="stFileUploader"] small, [data-testid="stFileUploaderDropzone"] span { color: var(--muted) !important; }
[data-testid="stToast"] { background: var(--card) !important; border: 1px solid var(--line-strong); color: var(--text) !important; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #101A2F 0%, #0B1325 100%) !important; border-right: 1px solid var(--line); }
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: .2rem; }
.brand { display: flex; align-items: center; gap: 12px; padding: 4px 2px 14px; }
.brand-text { font-weight: 800; font-size: 1.12rem; line-height: 1.15; color: var(--text); }
.brand-text small { display: block; margin-top: 3px; font-size: .72rem; font-weight: 500; color: var(--muted); letter-spacing: .4px; }
.side-label { margin: 14px 2px 6px; font-size: .7rem; font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase; color: var(--muted); }
.st-key-history { background: rgba(8, 13, 27, .35); border: 1px solid var(--line); border-radius: 14px; padding: 6px; }
.st-key-history .stButton > button {
  justify-content: flex-start; text-align: left; min-height: 38px; background: transparent !important; border: 1px solid transparent !important; font-weight: 500;
}
.st-key-history .stButton > button p { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.st-key-history .stButton > button:hover { background: rgba(59, 130, 246, .14) !important; border-color: var(--line-strong) !important; box-shadow: none; }
.profile { display: flex; align-items: center; gap: 12px; margin: 14px 0 8px; padding: 12px; border-radius: 14px; background: rgba(22, 36, 61, .75); border: 1px solid var(--line); }
.avatar { width: 38px; height: 38px; flex: 0 0 38px; border-radius: 50%; display: grid; place-items: center; font-weight: 800; color: #fff; background: var(--grad); }
.profile-text { min-width: 0; display: flex; flex-direction: column; }
.profile-text b { color: var(--text); font-size: .92rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.profile-text span { color: var(--muted); font-size: .76rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pdf-status { background: rgba(34, 211, 238, .08); border: 1px solid rgba(34, 211, 238, .4); border-radius: 12px; padding: 10px 12px; color: var(--text); font-size: .84rem; line-height: 1.6; overflow-wrap: anywhere; }

/* ---------- Top bar & chips ---------- */
.topbar { display: flex; justify-content: flex-end; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: .4rem; }
.chip { display: inline-flex; align-items: center; gap: 8px; padding: 6px 12px; border-radius: 999px; font-size: .78rem; color: #CBD5E1; background: rgba(22, 36, 61, .7); border: 1px solid var(--line); backdrop-filter: blur(8px); }
.chip i { width: 7px; height: 7px; border-radius: 50%; background: #34D399; box-shadow: 0 0 8px #34D399; }
.chip-pdf { border-color: rgba(34, 211, 238, .45); color: var(--cyan); }

/* ---------- Welcome ---------- */
.welcome { text-align: center; padding: 2.2rem 0 1.2rem; animation: rise .6s ease both; }
.orb { width: 118px; height: 118px; margin: 0 auto 14px; background: url("__ORB__") center / contain no-repeat; filter: drop-shadow(0 0 26px rgba(34, 211, 238, .45)); animation: floaty 5s ease-in-out infinite; }
.welcome-title { font-size: clamp(1.9rem, 3.6vw, 2.8rem); font-weight: 800; letter-spacing: -1px; background: linear-gradient(100deg, #F8FAFC 30%, #22D3EE 100%); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.welcome-sub { margin-top: 8px; color: var(--muted); font-size: 1.02rem; }
.st-key-suggestions .stButton > button {
  display: flex; flex-direction: column; align-items: flex-start; justify-content: center; gap: 4px; text-align: left;
  min-height: 98px; padding: 16px 18px; border-radius: 16px; font-size: 1.02rem;
  background: linear-gradient(135deg, rgba(22, 36, 61, .95), rgba(16, 26, 47, .95)) !important; border: 1px solid var(--line) !important;
}
.st-key-suggestions .stButton > button::after { display: block; font-size: .82rem; font-weight: 400; color: var(--muted); }
.st-key-suggestions .stButton > button:hover { border-color: var(--cyan) !important; transform: translateY(-3px); box-shadow: 0 12px 30px rgba(0, 0, 0, .35), var(--glow); }

/* ---------- Chat messages ---------- */
[data-testid="stChatMessage"] {
  background: rgba(22, 36, 61, .72); border: 1px solid var(--line); border-radius: 18px; padding: 16px 20px; margin-bottom: 12px;
  max-width: 94%; backdrop-filter: blur(10px); box-shadow: 0 8px 26px rgba(0, 0, 0, .18); animation: rise .35s ease both;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
  flex-direction: row-reverse; margin-left: auto; width: fit-content; max-width: 80%;
  background: linear-gradient(135deg, rgba(37, 99, 235, .42), rgba(34, 211, 238, .14)); border-color: var(--line-strong);
}
[data-testid="stChatMessageAvatarUser"] { background: var(--grad) !important; color: #fff !important; }
[data-testid="stChatMessageAvatarAssistant"] { background: #0B1730 !important; border: 1px solid rgba(34, 211, 238, .55); color: var(--cyan) !important; }
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color: var(--text) !important; line-height: 1.75; }
[data-testid="stChatMessage"] a { color: var(--cyan) !important; }
[data-testid="stChatMessage"] h1, [data-testid="stChatMessage"] h2, [data-testid="stChatMessage"] h3 { color: #E0F7FF !important; }
[data-testid="stChatMessage"] code { background: rgba(8, 13, 27, .75) !important; color: #7DE9FF !important; border-radius: 6px; }
[data-testid="stChatMessage"] pre, [data-testid="stCode"] { background: #060B18 !important; border: 1px solid var(--line-strong); border-radius: 12px; }
[data-testid="stChatMessage"] table { border-collapse: collapse; width: 100%; }
[data-testid="stChatMessage"] th { background: rgba(37, 99, 235, .3); color: var(--text); }
[data-testid="stChatMessage"] td, [data-testid="stChatMessage"] th { border: 1px solid var(--line); padding: 8px 10px; }

/* ---------- Loading animation ---------- */
.typing { display: flex; align-items: center; gap: 6px; padding: 4px 0; }
.typing span { width: 9px; height: 9px; border-radius: 50%; background: var(--cyan); animation: bounce 1.2s infinite ease-in-out; }
.typing span:nth-child(2) { animation-delay: .15s; background: var(--electric); }
.typing span:nth-child(3) { animation-delay: .3s; background: var(--blue); }
.typing em { margin-left: 8px; font-style: normal; color: var(--muted); font-size: .88rem; }

/* ---------- Composer ---------- */
.st-key-composer { position: sticky; bottom: 0; z-index: 20; padding: 14px 0 10px; background: linear-gradient(180deg, rgba(8, 13, 27, 0), #080D1B 32%); }
.st-key-composer [data-testid="stForm"] {
  padding: 10px 12px; border: 1px solid var(--line-strong); border-radius: 22px;
  background: rgba(16, 26, 47, .92); backdrop-filter: blur(12px); box-shadow: 0 10px 36px rgba(0, 0, 0, .45), var(--glow);
}
.st-key-composer [data-testid="stForm"]:focus-within { border-color: var(--cyan); }
.st-key-composer [data-testid="stTextInput"] input { background: transparent !important; border: none !important; font-size: 1.02rem; box-shadow: none !important; }
.st-key-composer [data-testid="stFormSubmitButton"] > button { min-height: 46px; border-radius: 14px; }
.composer-note { text-align: center; color: var(--muted); font-size: .74rem; margin-top: 8px; }

/* ---------- Animations ---------- */
@keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes floaty { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
@keyframes bounce { 0%, 80%, 100% { transform: scale(.55); opacity: .5; } 40% { transform: scale(1); opacity: 1; } }
@keyframes drift { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(22px, -18px); } }

@media (max-width: 768px) {
  [data-testid="stMainBlockContainer"], .main .block-container { padding: .8rem .9rem 1rem !important; }
  [data-testid="stChatMessage"], [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { max-width: 100%; padding: 12px 14px; }
}
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
"""

AUTH_CSS = """
<style>
/* Full-screen split layout: remove Streamlit page padding on the login page only */
[data-testid="stMainBlockContainer"], .main .block-container { max-width: 100% !important; padding: 0 !important; }
[data-testid="stAppViewContainer"] { overflow-x: hidden; }
.st-key-auth_root [data-testid="stHorizontalBlock"] { gap: 0 !important; flex-wrap: wrap; }
.st-key-auth_root [data-testid="stVerticalBlock"] { gap: 0; }
.st-key-auth_root [data-testid="stMarkdownContainer"] { width: 100%; }

.hero {
  position: relative; overflow: hidden; min-height: 100vh; min-height: 100dvh; padding: 44px 56px;
  display: flex; flex-direction: column; justify-content: space-between;
  background:
    linear-gradient(to top, rgba(8, 13, 27, .94) 0%, rgba(8, 13, 27, .6) 30%, rgba(8, 13, 27, 0) 58%),
    url("__NEURAL__") center / cover no-repeat,
    radial-gradient(circle at 18% 12%, rgba(37, 99, 235, .45), transparent 46%),
    radial-gradient(circle at 88% 88%, rgba(34, 211, 238, .25), transparent 46%),
    linear-gradient(160deg, #0C1633 0%, #080D1B 75%);
}
.hero::before, .hero::after { content: ""; position: absolute; border-radius: 50%; filter: blur(70px); pointer-events: none; animation: drift 11s ease-in-out infinite; }
.hero::before { width: 320px; height: 320px; top: 8%; right: -60px; background: rgba(34, 211, 238, .22); }
.hero::after { width: 380px; height: 380px; bottom: -80px; left: -90px; background: rgba(37, 99, 235, .3); animation-delay: -5s; }
.hero > * { position: relative; z-index: 1; }
.hero-top { display: flex; align-items: center; gap: 14px; }
.hero-brand { font-size: 1.35rem; font-weight: 800; letter-spacing: -.3px; color: var(--text); }
.hero-badge { display: inline-flex; align-items: center; gap: 9px; padding: 7px 14px; border-radius: 999px; font-size: .8rem; color: #CFF7FF; background: rgba(34, 211, 238, .1); border: 1px solid rgba(34, 211, 238, .38); backdrop-filter: blur(8px); }
.hero-badge i { width: 7px; height: 7px; border-radius: 50%; background: var(--cyan); box-shadow: 0 0 10px var(--cyan); }
.hero-title { margin: 18px 0 12px; font-size: clamp(2.2rem, 4.4vw, 3.8rem); line-height: 1.05; font-weight: 800; letter-spacing: -1.6px; color: var(--text); text-shadow: 0 2px 30px rgba(8, 13, 27, .8); }
.hero-title span { background: linear-gradient(100deg, #60A5FA, #22D3EE); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.hero-sub { max-width: 480px; color: #B6C4D9 !important; font-size: 1.04rem; line-height: 1.7; }
.hero-chips { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
.hero-chips span { padding: 8px 14px; border-radius: 12px; font-size: .84rem; color: var(--text); background: rgba(16, 26, 47, .7); border: 1px solid var(--line); backdrop-filter: blur(10px); transition: all .2s; }
.hero-chips span:hover { border-color: var(--cyan); transform: translateY(-2px); box-shadow: var(--glow); }

.st-key-auth_card {
  width: 100%; max-width: 460px; margin: 0 auto; padding: 34px 34px 26px; border-radius: 26px;
  background: linear-gradient(145deg, rgba(22, 36, 61, .78), rgba(16, 26, 47, .7));
  border: 1px solid var(--line-strong); backdrop-filter: blur(18px);
  box-shadow: 0 30px 80px rgba(0, 0, 0, .55), 0 0 40px rgba(37, 99, 235, .18); animation: rise .6s ease both;
}
.auth-brand { display: flex; align-items: center; gap: 14px; margin-bottom: 20px; }
.auth-name { font-size: 1.4rem; font-weight: 800; color: var(--text); letter-spacing: -.4px; }
.auth-tag { font-size: .84rem; color: var(--muted); margin-top: 2px; }
.st-key-auth_card [data-testid="stForm"] { border: none; padding: 0; background: transparent; }
.st-key-auth_card [data-testid="stFormSubmitButton"] > button { min-height: 48px; font-size: 1rem; margin-top: 6px; }

@media (max-width: 900px) {
  .st-key-auth_root [data-testid="stColumn"] { min-width: 100% !important; flex: 1 1 100% !important; }
  .hero { min-height: 40vh; padding: 28px 22px; gap: 26px; }
  .hero-sub, .hero-chips { display: none; }
  .st-key-auth_card { margin: 22px auto; padding: 24px 20px; max-width: 94%; }
}
</style>
"""


def _render(css):
    st.markdown(css, unsafe_allow_html=True)


def apply_custom_style():
    """Global dark-blue theme (inject once per run, before any UI)."""
    _render(BASE_CSS.replace("__LOGO__", _data_uri(_logo_svg())).replace("__ORB__", _data_uri(_orb_svg())))


def apply_auth_style():
    """Extra rules for the full-screen split login / sign-up page."""
    _render(AUTH_CSS.replace("__NEURAL__", _data_uri(_neural_svg())))


def apply_chat_style(active_chat_id=None, suggestions=()):
    """Per-run rules: highlight the active chat and add suggestion-card captions."""
    rules = []
    if active_chat_id is not None:
        rules.append(
            f'.st-key-chat_{int(active_chat_id)} button {{ background: rgba(37, 99, 235, .28) !important; '
            f'border-color: rgba(59, 130, 246, .55) !important; }}'
        )
    for item in suggestions:
        desc = item["desc"].replace('"', "'")
        rules.append(f'.st-key-sg_{item["key"]} button::after {{ content: "{desc}"; }}')
    if rules:
        _render("<style>" + " ".join(rules) + "</style>")
