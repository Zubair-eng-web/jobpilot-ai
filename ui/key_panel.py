import os

import streamlit as st

from app import config
from app.services import secrets_store as S

MARKERS = ["api key", "api_key", "permission_denied", "unauthenticated", "expired", "quota"]


def looks_like_key_error(e):
    s = str(e).lower()
    return any(m in s for m in MARKERS)


def _enabled():
    if os.getenv("APP_PASSWORD"):
        return True
    return not os.getenv("RENDER")


def _test_gemini(key):
    try:
        from google import genai

        c = genai.Client(api_key=key)
        c.models.generate_content(model=config.GEMINI_MODEL, contents="ping")
        return True, ""
    except Exception as e:
        msg = str(e).replace(key, "***")
        if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            return True, "Key sahi lagti hai lekin abhi rate limit hai."
        return False, msg[:220]


def _body(prefix):
    flash = st.session_state.pop("key_flash", None)
    if flash:
        st.success(flash)
    name = st.selectbox("Konsi key?", S.MANAGED, key=prefix + "_name")
    info = S.status(name)
    st.caption("Status: " + info["source"] + ((" | " + info["masked"]) if info["masked"] else ""))
    with st.form(prefix + "_form", clear_on_submit=True):
        val = st.text_input("Nayi key paste karo", type="password")
        go = st.form_submit_button("Test & Save")
    if go:
        val = (val or "").strip().strip('"').strip("'")
        if not val:
            st.warning("Box khali hai.")
        else:
            ok, note = (True, "")
            if name == "GEMINI_API_KEY":
                ok, note = _test_gemini(val)
            if not ok:
                st.error("Key kaam nahi kar rahi: " + note)
            else:
                try:
                    S.set_secret(name, val)
                    st.session_state.key_problem = False
                    st.session_state.key_flash = name + " save ho gayi. " + note + " Ab apna sawal dobara bhejo."
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error("Save nahi hui: " + str(e)[:150])
    if info["source"].startswith("saved") and st.button("Saved key hatao (.env wali use karo)", key=prefix + "_del"):
        S.delete_secret(name)
        st.session_state.key_flash = "Saved key hata di gayi."
        st.rerun()


def render_key_panel(compact=True):
    if not _enabled():
        st.caption("API key panel band hai. Online par APP_PASSWORD set karo.")
        return
    if compact:
        with st.expander("API keys (change / renew)"):
            _body("kp_side")
    else:
        st.error("API KEY PROBLEM: key expire ya invalid lagti hai. Neeche nayi key paste karo.")
        _body("kp_main")
