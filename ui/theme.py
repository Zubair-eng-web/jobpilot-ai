import streamlit as st

CSS = '''
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&display=swap');

html, body, [class*="css"], .stMarkdown, button, input, textarea {
    font-family: 'JetBrains Mono', 'Fira Code', Consolas, monospace !important;
}

.stApp {
    background:
        radial-gradient(800px 400px at 15% -10%, rgba(0,255,156,0.10), transparent 60%),
        radial-gradient(600px 400px at 100% 10%, rgba(0,180,255,0.06), transparent 55%),
        #050A08;
}

.stApp::before {
    content: "";
    position: fixed; inset: 0; pointer-events: none; z-index: 999;
    background: repeating-linear-gradient(
        0deg, rgba(0,0,0,0) 0px, rgba(0,0,0,0) 2px, rgba(0,255,156,0.025) 3px);
}

#MainMenu, footer { visibility: hidden; }

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #08110D 0%, #050A08 100%);
    border-right: 1px solid rgba(0,255,156,0.35);
    box-shadow: 4px 0 24px rgba(0,255,156,0.07);
}
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {
    color: #00FF9C; font-size: 0.85rem; letter-spacing: 2px; text-transform: uppercase;
    border-bottom: 1px dashed rgba(0,255,156,0.3); padding-bottom: 4px;
}
section[data-testid="stSidebar"] h2::before, section[data-testid="stSidebar"] h3::before { content: "# "; opacity: 0.6; }

.jp-term {
    border: 1px solid rgba(0,255,156,0.5);
    border-radius: 6px;
    background: rgba(2,10,6,0.85);
    box-shadow: 0 0 22px rgba(0,255,156,0.15), inset 0 0 30px rgba(0,255,156,0.04);
    margin-bottom: 16px;
    overflow: hidden;
}
.jp-bar {
    display: flex; align-items: center; gap: 8px; padding: 8px 14px;
    background: rgba(0,255,156,0.08); border-bottom: 1px solid rgba(0,255,156,0.3);
    font-size: 0.75rem; color: #7FFFC8;
}
.jp-dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.jp-body { padding: 16px 20px; }
.jp-title {
    margin: 0; font-size: 1.8rem; font-weight: 700; color: #00FF9C; letter-spacing: 2px;
    text-shadow: 0 0 8px rgba(0,255,156,0.8), 0 0 24px rgba(0,255,156,0.4);
}
.jp-cursor { display: inline-block; width: 0.6em; background: #00FF9C; margin-left: 4px;
    animation: jpblink 1s steps(1) infinite; }
@keyframes jpblink { 50% { opacity: 0; } }
.jp-sub { margin: 6px 0 12px 0; color: #7FD8B0; font-size: 0.85rem; }
.jp-status { display: flex; gap: 8px; flex-wrap: wrap; }
.jp-chip {
    padding: 3px 10px; border-radius: 3px; font-size: 0.7rem; font-weight: 700;
    border: 1px solid rgba(0,255,156,0.5); color: #00FF9C; background: rgba(0,255,156,0.07);
}
.jp-chip.on { border-color: #FF4D6D; color: #FF4D6D; background: rgba(255,77,109,0.10);
    text-shadow: 0 0 6px rgba(255,77,109,0.6); }

[data-testid="stChatMessage"] {
    background: rgba(0,255,156,0.03);
    border: 1px solid rgba(0,255,156,0.18);
    border-left: 3px solid #00FF9C;
    border-radius: 4px;
    padding: 12px 16px; margin-bottom: 10px;
}
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li { color: #C8FFE6; }

[data-testid="stChatInput"] {
    border: 1px solid #00FF9C !important; border-radius: 4px !important;
    background: #07110C !important; box-shadow: 0 0 14px rgba(0,255,156,0.25);
}

.stButton > button {
    border-radius: 3px; border: 1px solid rgba(0,255,156,0.5);
    background: rgba(0,255,156,0.05); color: #00FF9C; font-weight: 500;
    transition: all 0.15s ease; width: 100%; text-align: left;
}
.stButton > button:hover {
    background: rgba(0,255,156,0.18); border-color: #00FF9C; color: #FFFFFF;
    box-shadow: 0 0 14px rgba(0,255,156,0.45);
}
.stButton > button::before { content: "> "; opacity: 0.7; }

[data-testid="stTextInput"] input, [data-testid="stFileUploader"] section {
    border-radius: 3px !important; background: #07110C !important;
    border: 1px solid rgba(0,255,156,0.35) !important; color: #C8FFE6 !important;
}
[data-testid="stMetric"] {
    border: 1px solid rgba(0,255,156,0.25); border-radius: 4px; padding: 6px 10px;
    background: rgba(0,255,156,0.04);
}
[data-testid="stMetricValue"] { color: #00FF9C; text-shadow: 0 0 8px rgba(0,255,156,0.6); }

.jp-login { max-width: 520px; margin: 8vh auto 0 auto; }
.jp-warn { color: #FF4D6D; font-size: 0.8rem; }

::-webkit-scrollbar { width: 8px; }
::-webkit-scrollbar-thumb { background: rgba(0,255,156,0.45); border-radius: 4px; }
</style>
'''


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def term_box(title, subtitle="", chips=None, window="root@jobpilot:~"):
    chips = chips or []
    chip_html = ""
    for label, on in chips:
        cls = "jp-chip on" if on else "jp-chip"
        chip_html += '<span class="' + cls + '">' + label + "</span>"
    html = (
        '<div class="jp-term">'
        '<div class="jp-bar">'
        '<span class="jp-dot" style="background:#FF5F56"></span>'
        '<span class="jp-dot" style="background:#FFBD2E"></span>'
        '<span class="jp-dot" style="background:#27C93F"></span>'
        '<span style="margin-left:8px">' + window + "</span></div>"
        '<div class="jp-body">'
        '<h1 class="jp-title">' + title + '<span class="jp-cursor">&nbsp;</span></h1>'
        '<div class="jp-sub">' + subtitle + "</div>"
        '<div class="jp-status">' + chip_html + "</div>"
        "</div></div>"
    )
    st.markdown(html, unsafe_allow_html=True)
