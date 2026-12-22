import json
import os
import time
import streamlit as st

# --- CONFIGURATION ---
st.set_page_config(page_title="Dynamic Lab Clock", layout="wide")

# BULLETPROOF FULLSCREEN HACK
st.markdown("""
    <style>
        .block-container {
            padding: 0rem !important;
            max-width: 100% !important;
            overflow: hidden !important;
        }
        header { visibility: hidden !important; height: 0px !important; }
        footer { visibility: hidden !important; height: 0px !important; }

        .stTabs [data-baseweb="tab-panel"] {
            padding: 0 !important;
            height: calc(100vh - 55px) !important;
            overflow: hidden !important;
        }

        iframe {
            height: 100% !important;
            width: 100vw !important;
            border: none !important;
            overflow: hidden !important;
        }
    </style>
""", unsafe_allow_html=True)

SETTINGS_FILE = "settings.json"
SYNC_INTERVAL_SECONDS = 5  # 15 minutes

DEFAULT_FONTS = {
    "date": "min(15vw, 15vh)",
    "time": "min(45vw, 45vh)",
    "msg": "min(8vw, 10vh)",
}

DEFAULT_COLORS = {
    "clock_bg": "#000000",
    "clock_fg": "#ffffff",
    "msg_bg": "#000000",
    "msg_fg": "#ff8c00",
}

DEFAULT_SETTINGS = {
    "message": "Lab Open",
    "fonts": DEFAULT_FONTS,
    "colors": DEFAULT_COLORS,
}


def _write_settings_atomic(data: dict) -> None:
    tmp_path = f"{SETTINGS_FILE}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    os.replace(tmp_path, SETTINGS_FILE)


@st.cache_data(ttl=SYNC_INTERVAL_SECONDS, show_spinner=False)
def load_settings(bucket: int) -> dict:
    """Reads settings.json at most once every 15 minutes per worker."""
    if not os.path.exists(SETTINGS_FILE):
        _write_settings_atomic(DEFAULT_SETTINGS)
        return {
            "message": DEFAULT_SETTINGS["message"],
            "fonts": DEFAULT_FONTS.copy(),
            "colors": DEFAULT_COLORS.copy(),
        }

    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        data = {}

    fonts = data.get("fonts")
    merged_fonts = {**DEFAULT_FONTS, **(fonts if isinstance(fonts, dict) else {})}

    colors = data.get("colors")
    merged_colors = {**DEFAULT_COLORS, **(colors if isinstance(colors, dict) else {})}

    message = data.get("message", DEFAULT_SETTINGS["message"])
    if not isinstance(message, str):
        message = DEFAULT_SETTINGS["message"]

    return {
        "message": message,
        "fonts": merged_fonts,
        "colors": merged_colors,
    }


def save_settings(data: dict) -> None:
    _write_settings_atomic(data)
    load_settings.clear()


def current_15m_bucket() -> int:
    return int(time.time() // SYNC_INTERVAL_SECONDS)


# --- APP LAYOUT ---
tab_display, tab_settings = st.tabs(["⏱️ Clock Display", "⚙️ Settings"])

bucket = current_15m_bucket()
current_settings = load_settings(bucket)
current_message = current_settings["message"]
current_fonts = current_settings["fonts"]
current_colors = current_settings["colors"]

# --- 1. SETTINGS TAB ---
with tab_settings:
    with st.form("settings_form"):
        st.subheader("1. Lab Message")
        message_input = st.text_input(
            "Single-line message",
            value=current_message,
        )

        st.subheader("2. Font Sizes (CSS)")
        font_cols = st.columns(3)
        date_font = font_cols[0].text_input("Date Font Size", value=current_fonts["date"])
        time_font = font_cols[1].text_input("Time Font Size", value=current_fonts["time"])
        msg_font = font_cols[2].text_input("Message Font Size", value=current_fonts["msg"])

        st.subheader("3. Colors")
        color_cols = st.columns(4)
        clock_bg = color_cols[0].color_picker("Clock Background", value=current_colors["clock_bg"])
        clock_fg = color_cols[1].color_picker("Clock Text", value=current_colors["clock_fg"])
        msg_bg = color_cols[2].color_picker("Message Background", value=current_colors["msg_bg"])
        msg_fg = color_cols[3].color_picker("Message Text", value=current_colors["msg_fg"])

        if st.form_submit_button("💾 Save Settings"):
            new_settings = {
                "message": message_input.strip(),
                "fonts": {
                    "date": date_font.strip() or DEFAULT_FONTS["date"],
                    "time": time_font.strip() or DEFAULT_FONTS["time"],
                    "msg": msg_font.strip() or DEFAULT_FONTS["msg"],
                },
                "colors": {
                    "clock_bg": clock_bg,
                    "clock_fg": clock_fg,
                    "msg_bg": msg_bg,
                    "msg_fg": msg_fg,
                },
            }
            save_settings(new_settings)
            st.rerun()

    st.caption(f"Sync window: every 15 minutes (bucket #{bucket}).")

# --- 2. DISPLAY TAB ---
with tab_display:
    message_json = json.dumps(current_message)

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            *, *::before, *::after {{
                box-sizing: border-box;
            }}
            body, html {{
                margin: 0; padding: 0;
                width: 100%; height: 100%;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background-color: {current_colors["clock_bg"]};
                display: flex;
                flex-direction: column;
                overflow: hidden;
            }}

            #content {{
                flex: 1;
                width: 100%;
                background-color: {current_colors["clock_bg"]};
                color: {current_colors["clock_fg"]};
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;
                text-align: center;
                padding: 2vh 3vw;
                overflow: hidden;
            }}

            #date-label {{
                font-size: {current_fonts["date"]};
                font-weight: 800;
                line-height: 0.9;
                margin-bottom: 2vh;
                opacity: 0.95;
            }}
            #clock-label {{
                font-size: {current_fonts["time"]};
                font-weight: 800;
                line-height: 0.9;
                margin-bottom: 3vh;
            }}

            #msg-bar {{
                width: 100%;
                background-color: {current_colors["msg_bg"]};
                color: {current_colors["msg_fg"]};
                font-size: {current_fonts["msg"]};
                font-weight: 700;
                padding: 2vh 3vw;
                text-align: center;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
                border-top: 1px solid rgba(255, 255, 255, 0.12);
            }}
        </style>
    </head>
    <body>
        <div id="content">
            <div id="date-label"></div>
            <div id="clock-label">00:00:00</div>
        </div>
        <div id="msg-bar"></div>

        <script>
            const labMessage = {message_json};
            document.getElementById('msg-bar').innerText = labMessage;

            const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
            const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

            function updateClock() {{
                const now = new Date();
                const hh = String(now.getHours()).padStart(2, '0');
                const mm = String(now.getMinutes()).padStart(2, '0');
                const ss = String(now.getSeconds()).padStart(2, '0');
                document.getElementById('clock-label').innerText = `${{hh}}:${{mm}}:${{ss}}`;

                const dd = String(now.getDate()).padStart(2, '0');
                const mmm = months[now.getMonth()];
                const yyyy = now.getFullYear();
                const weekday = days[now.getDay()];
                document.getElementById('date-label').innerText = `${{dd}} ${{mmm}} ${{yyyy}} (${{weekday}})`;
            }}

            updateClock();
            setInterval(updateClock, 200);
        </script>
    </body>
    </html>
    """

    st.components.v1.html(html_code, height=600)

time.sleep(SYNC_INTERVAL_SECONDS)
st.rerun()
