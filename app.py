import streamlit as st
import time
import base64
import os
import sqlite3
import json
from google import genai
from google.genai import types

# --- CORE APPLICATION INITIALIZATION ---
st.set_page_config(page_title="R", layout="centered")

# --- DATABASE MANAGEMENT ARCHITECTURE (SQLITE) ---
DB_FILE = "riley_save_data.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS game_save (
            id INTEGER PRIMARY KEY,
            game_stage TEXT,
            player_gender TEXT,
            player_name TEXT,
            trust_score INTEGER,
            current_level INTEGER,
            unlocked_milestones TEXT,
            chat_history TEXT,
            api_key TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_game_data():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Convert lists/dicts into JSON strings for database storage
    chat_json = json.dumps(st.session_state.chat_history)
    milestones_json = json.dumps(st.session_state.unlocked_milestones)
    
    cursor.execute("SELECT id FROM game_save WHERE id = 1")
    exists = cursor.fetchone()
    
    if exists:
        cursor.execute("""
            UPDATE game_save SET 
                game_stage = ?, player_gender = ?, player_name = ?, 
                trust_score = ?, current_level = ?, unlocked_milestones = ?, 
                chat_history = ?, api_key = ? WHERE id = 1
        """, (
            st.session_state.game_stage, st.session_state.player_gender, st.session_state.player_name,
            st.session_state.trust_score, st.session_state.current_level, milestones_json,
            chat_json, st.session_state.api_key
        ))
    else:
        cursor.execute("""
            INSERT INTO game_save (
                id, game_stage, player_gender, player_name, trust_score, 
                current_level, unlocked_milestones, chat_history, api_key
            ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            st.session_state.game_stage, st.session_state.player_gender, st.session_state.player_name,
            st.session_state.trust_score, st.session_state.current_level, milestones_json,
            chat_json, st.session_state.api_key
        ))
    conn.commit()
    conn.close()

def load_game_data():
    if not os.path.exists(DB_FILE):
        return False
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM game_save WHERE id = 1")
    row = cursor.fetchone()
    conn.close()
    
    if row:
        st.session_state.game_stage = row[1]
        st.session_state.player_gender = row[2]
        st.session_state.player_name = row[3]
        st.session_state.trust_score = row[4]
        st.session_state.current_level = row[5]
        st.session_state.unlocked_milestones = json.loads(row[6])
        st.session_state.chat_history = json.loads(row[7])
        st.session_state.api_key = row[8]
        return True
    return False

def reset_game_data():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    st.session_state.clear()
    st.rerun()

# Initialize Database on boot
init_db()

# --- ENGINE STATE INITIALIZATION ---
# Try loading existing save before setting defaults
if "initialized" not in st.session_state:
    if load_game_data():
        st.session_state.initialized = True
    else:
        st.session_state.game_stage = "loading"
        st.session_state.player_gender = None
        st.session_state.player_name = ""
        st.session_state.chat_history = []
        st.session_state.api_key = ""
        st.session_state.intro_step = 0
        st.session_state.trust_score = 0
        st.session_state.current_level = 1
        st.session_state.unlocked_milestones = []
        st.session_state.initialized = True

# --- SECURE BASE64 IMAGE ENCODER FOR CUSTOM PFPs ---
def get_avatar_base64(file_path):
    if os.path.exists(file_path):
        with open(file_path, "rb") as image_file:
            return f"data:image/png;base64,{base64.b64encode(image_file.read()).decode()}"
    return None

riley_pfp = get_avatar_base64("assets/riley_avatar.png")
player_pfp = get_avatar_base64("assets/player_avatar.png")

riley_src = riley_pfp if riley_pfp else "https://api.dicebear.com/7.x/bottts-neutral/svg?seed=Riley"
player_src = player_pfp if player_pfp else "https://api.dicebear.com/7.x/identicon/svg?seed=Player"

# --- SYSTEM UI ARCHITECTURE OVERRIDES (CSS) ---
st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght=500;700&family=Share+Tech+Mono&family=Inter:wght=300;400;500&display=swap');
    
    .stApp {{ 
        background-color: #01162b !important; 
        color: #d2dbeb !important;
        font-family: 'Inter', sans-serif;
    }}
    
    h1, h2, h3, .app-title {{
        font-family: 'Cinzel', serif !important;
        letter-spacing: 3px;
        color: #d2dbeb !important;
    }}
    
    .app-title-large {{
        font-family: 'Cinzel', serif;
        font-size: 5rem;
        font-weight: 700;
        text-align: center;
        margin-top: 3rem;
        color: #d2dbeb;
        letter-spacing: 12px;
        text-shadow: 0 0 20px rgba(210,219,235,0.15);
    }}

    .chat-container {{
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
        margin-top: 1rem;
        margin-bottom: 1rem;
    }}

    .bubble-left {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        align-self: flex-start;
        max-width: 75%;
        animation: fadeIn 0.4s ease-out;
    }}
    .bubble-left .text-content {{
        background-color: #00223d;
        color: #d2dbeb;
        padding: 14px 18px;
        border-radius: 2px 16px 16px 16px;
        border-left: 3px solid #6a90b4;
        font-size: 0.95rem;
        line-height: 1.5;
    }}

    .bubble-right {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        align-self: flex-end;
        flex-direction: row-reverse;
        max-width: 75%;
        animation: fadeIn 0.4s ease-out;
    }}
    .bubble-right .text-content {{
        background-color: #00385a;
        color: #f0f4f8;
        padding: 14px 18px;
        border-radius: 16px 2px 16px 16px;
        border-right: 3px solid #94a2bf;
        font-size: 0.95rem;
        line-height: 1.5;
    }}

    .chat-avatar {{
        width: 42px;
        height: 42px;
        border-radius: 50%;
        object-fit: cover;
        box-shadow: 0 0 10px rgba(0,0,0,0.3);
        border: 1px solid rgba(255,255,255,0.1);
    }}

    .sender-name {{
        font-size: 0.75rem;
        font-family: 'Share Tech Mono', monospace;
        color: #6a90b4;
        margin-bottom: 4px;
        text-transform: uppercase;
        letter-spacing: 1px;
    }}
    .bubble-right .sender-name {{
        text-align: right;
        color: #94a2bf;
    }}

    .stButton>button {{ 
        background-color: transparent; 
        color: #6a90b4; 
        border: 1px solid #6a90b4;
        border-radius: 0px;
        font-family: 'Share Tech Mono', monospace;
        transition: all 0.3s ease;
        padding: 10px 24px;
        width: 100%;
    }}
    .stButton>button:hover {{ 
        background-color: #6a90b4; 
        color: #01162b;
        box-shadow: 0 0 12px rgba(106,144,180,0.4);
    }}
    
    .system-terminal {{
        font-family: 'Share Tech Mono', monospace;
        color: #6a90b4;
        background-color: rgba(0,34,61,0.4);
        padding: 15px;
        border-left: 2px solid #6a90b4;
        margin: 20px 0;
    }}

    .achievement-banner {{
        font-family: 'Share Tech Mono', monospace;
        background: linear-gradient(90deg, #022340 0%, #00162b 100%);
        border: 1px solid #bf9456;
        border-left: 5px solid #bf9456;
        padding: 12px 20px;
        margin-bottom: 1rem;
        color: #f0f4f8;
        animation: fadeIn 0.5s ease-out;
    }}

    .lore-notice {{
        font-family: 'Share Tech Mono', monospace;
        color: #94a2bf;
        background-color: rgba(10, 35, 60, 0.6);
        padding: 18px;
        border: 1px dashed rgba(106, 144, 180, 0.4);
        font-size: 0.85rem;
        line-height: 1.6;
        margin-top: 1.5rem;
    }}

    .dashboard-channel {{
        background-color: #00223d;
        border: 1px solid rgba(106, 144, 180, 0.2);
        padding: 20px;
        margin-top: 1.5rem;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }}

    @keyframes fadeIn {{
        0% {{ opacity: 0; transform: translateY(5px); }}
        100% {{ opacity: 1; transform: translateY(0); }}
    }}
    </style>
""", unsafe_allow_html=True)

# --- CONTROL SIDEBAR PANEL ---
with st.sidebar:
    st.markdown('<p style="font-family:\'Share Tech Mono\'; color:#6a90b4; margin:0;">[ CORE CONFIG ]</p>', unsafe_allow_html=True)
    prev_key = st.session_state.api_key
    st.session_state.api_key = st.text_input("Gemini API Key (FREE):", type="password", value=st.session_state.api_key)
    if st.session_state.api_key != prev_key:
        save_game_data()
        
    st.markdown("---")
    
    # Track progression thresholds
    score = st.session_state.trust_score
    if score >= 100: new_lvl = 5
    elif score >= 60: new_lvl = 4
    elif score >= 30: new_lvl = 3
    elif score >= 10: new_lvl = 2
    else: new_lvl = 1

    if new_lvl > st.session_state.current_level:
        milestone_name = f"Trust Level {new_lvl}"
        if milestone_name not in st.session_state.unlocked_milestones:
            st.session_state.unlocked_milestones.append(milestone_name)
        st.session_state.current_level = new_lvl
        save_game_data()
        
    st.markdown(f"""
        <p style="font-family:'Share Tech Mono'; color:#94a2bf; font-size:0.85rem; line-height:1.6;">
        ENGINE: GEMINI_2.5_FLASH<br>
        SYNC INTEGRITY: {score} XP<br>
        TRUST ARCHITECTURE: <span style="color:#6a90b4; font-weight:bold;">LEVEL {st.session_state.current_level}</span><br>
        ACHIEVEMENTS: {len(st.session_state.unlocked_milestones)} UNLOCKED
        </p>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    if st.button("🚨 RESET ALL GAME SAVE"):
        reset_game_data()

# --- APPLICATION PROCESS PIPELINE ---

# STAGE 1: Loading
if st.session_state.game_stage == "loading":
    progress_container = st.empty()
    for percent in range(1, 101):
        progress_container.markdown(
            f'<div style="text-align:center; margin-top:12rem; font-family:\'Share Tech Mono\'; color:#6a90b4;">'
            f'- LOADING SECURITY INTERFACE -<br>{percent}%'
            f'</div>', unsafe_allow_html=True
        )
        time.sleep(0.01)
    st.session_state.game_stage = "app_prologue"
    save_game_data()
    st.rerun()

# STAGE 2: Lore Prologue
elif st.session_state.game_stage == "app_prologue":
    st.markdown('<h1 class="app-title-large">R</h1>', unsafe_allow_html=True)
    st.markdown('<div style="height: 1.5rem;"></div>', unsafe_allow_html=True)
    st.markdown(
        "<p style='line-height:1.8; font-weight:300;'>You are an ordinary university student at XX University. "
        "Exactly one month ago, your classmate, <b>Riley</b>, vanished. The police investigation yielded "
        "absolutely no leads, closing the case entirely. The world moved on without him.</p>"
        "<p style='line-height:1.8; font-weight:300;'>Today, a violent vibration rattles your phone. "
        "A blank, unauthorized application has forced itself onto your device screen. "
        "The icon is pitch black, housing nothing but a single, stark letter: <b>R</b>.</p>", 
        unsafe_allow_html=True
    )
    
    st.markdown(
        "<div class='lore-notice'>"
        "[FREE GEMINI SECURE NODE SYSTEM DETECTED]<br>"
        "To establish an active gateway link, pass your free operational key from Google AI Studio. "
        "Expand the left sidebar workspace [>] to insert your credentials into the Terminal Configuration Panel."
        "</div>",
        unsafe_allow_html=True
    )
    
    st.markdown('<div style="height: 1.5rem;"></div>', unsafe_allow_html=True)
    if st.button("EXECUTE SYSTEM BACKEND"):
        st.session_state.game_stage = "scripted_timeline"
        st.session_state.intro_step = 1
        save_game_data()
        st.rerun()

# STAGE 3: Scripted Setup Sequence
elif st.session_state.game_stage == "scripted_timeline":
    st.markdown('<h3 style="text-align:center;">INITIAL ENTRY POINT</h3>', unsafe_allow_html=True)
    st.markdown('<hr style="border-color: rgba(106,144,180,0.2);"/>', unsafe_allow_html=True)
    
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    
    if st.session_state.intro_step >= 1:
        st.markdown(f"""
            <div class="bubble-left"><img src="{riley_src}" class="chat-avatar">
                <div><div class="sender-name">Riley</div><div class="text-content">Who are you?</div></div>
            </div>
        """, unsafe_allow_html=True)

    if st.session_state.intro_step == 1:
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('<div style="height: 1rem;"></div>', unsafe_allow_html=True)
        with st.form("identity_lock"):
            gender_select = st.radio("Select Profile Identity Configuration:", ["Male", "Female", "Non-binary (Enby)"])
            submit = st.form_submit_button("REGISTER PROFILE IDENTITY")
            if submit:
                st.session_state.player_gender = gender_select
                if gender_select == "Male": st.session_state.player_name = "Sol"
                elif gender_select == "Female": st.session_state.player_name = "Nyx"
                else: st.session_state.player_name = "Aster"
                st.session_state.intro_step = 2
                save_game_data()
                st.rerun()

    if st.session_state.intro_step >= 2:
        st.markdown(f"""
            <div class="bubble-right"><img src="{player_src}" class="chat-avatar">
                <div><div class="sender-name">{st.session_state.player_name}</div><div class="text-content">I'm {st.session_state.player_name}.</div></div>
            </div>
            <div class="bubble-left"><img src="{riley_src}" class="chat-avatar">
                <div><div class="sender-name">Riley</div><div class="text-content">Is that really the truth? I don't know if I should trust you.</div></div>
            </div>
        """, unsafe_allow_html=True)

    if st.session_state.intro_step == 2:
        st.markdown('</div>', unsafe_allow_html=True)
        if st.button("SEND RESPONSE"):
            st.session_state.intro_step = 3
            save_game_data()
            st.rerun()

    if st.session_state.intro_step >= 3:
        st.markdown(f"""
            <div class="bubble-right"><img src="{player_src}" class="chat-avatar">
                <div><div class="sender-name">{st.session_state.player_name}</div><div class="text-content">I can say the same. I was opening my phone, and then suddenly there's this weird app. Are you.. really Riley?</div></div>
            </div>
            <div class="bubble-left"><img src="{riley_src}" class="chat-avatar">
                <div><div class="sender-name">Riley</div><div class="text-content">It is the truth. I'm trapped in this.. whatever.</div></div>
            </div>
        """, unsafe_allow_html=True)

    if st.session_state.intro_step == 3:
        st.markdown('</div>', unsafe_allow_html=True)
        if st.button("DEMAND SYSTEM EXPLANATION"):
            st.session_state.intro_step = 4
            save_game_data()
            st.rerun()

    if st.session_state.intro_step >= 4:
        st.markdown(f"""
            <div class="bubble-right"><img src="{player_src}" class="chat-avatar">
                <div><div class="sender-name">{st.session_state.player_name}</div><div class="text-content">How could that even happened? You've been missing for a month.</div></div>
            </div>
            <div class="bubble-left"><img src="{riley_src}" class="chat-avatar">
                <div><div class="sender-name">Riley</div><div class="text-content">I'm not sure, but right now one thing is sure. That without you, I'll be completely 'missing'.</div></div>
            </div>
        """, unsafe_allow_html=True)

    if st.session_state.intro_step == 4:
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('<div style="height: 1.5rem;"></div>', unsafe_allow_html=True)
        
        st.markdown(
            "<div style='font-style: italic; font-weight: 300; line-height: 1.7; opacity: 0.85;'>"
            "A heavy dilemma settles deep into your chest. If what this 'Riley' said is the absolute truth, then...<br><br>"
            "You decide to keep the application. You've been silently curious and deeply worried about Riley all month. "
            "You can only hope that, after this, you can learn more about what happened to Riley... "
            "And maybe, just maybe, find a way to get him out of there."
            "</div>", unsafe_allow_html=True
        )
        
        st.markdown('<div style="height: 1.5rem;"></div>', unsafe_allow_html=True)
        if st.button("INITIALIZE SECURE CHAT INTERFACE"):
            st.session_state.chat_history = [
                {"role": "model", "content": "Who are you?"},
                {"role": "user", "content": f"I'm {st.session_state.player_name}."},
                {"role": "model", "content": "Is that really the truth? I don't know if I should trust you."},
                {"role": "user", "content": "I can say the same. I was opening my phone, and then suddenly there's this weird app. Are you.. really Riley?"},
                {"role": "model", "content": "It is the truth. I'm trapped in this.. whatever."},
                {"role": "user", "content": "How could that even happened? You've been missing for a month."},
                {"role": "model", "content": "I'm not sure, but right now one thing is sure. That without you, I'll be completely 'missing'."}
            ]
            st.session_state.game_stage = "fade_transition"
            save_game_data()
            st.rerun()

# STAGE 4: Interstitial Transition
elif st.session_state.game_stage == "fade_transition":
    st.markdown('<div style="height: 12rem;"></div>', unsafe_allow_html=True)
    fade_space = st.empty()
    fade_space.markdown("<h4 style='text-align:center; opacity:0.3; font-family:\'Share Tech Mono\';'>[ SYNCHRONIZING WITH FREE GEMINI TERMINAL... ]</h4>", unsafe_allow_html=True)
    time.sleep(0.8)
    st.session_state.game_stage = "home_dashboard"
    save_game_data()
    st.rerun()

# STAGE 5: Home Dashboard Channel List
elif st.session_state.game_stage == "home_dashboard":
    st.markdown('<h3>R // CORE INDEX</h3>', unsafe_allow_html=True)
    st.markdown('<p style="font-family:\'Share Tech Mono\'; color:#6a90b4; font-size:0.8rem; margin:0;">ACTIVE ENCRYPTED CHANNELS: (1)</p>', unsafe_allow_html=True)
    st.markdown('<hr style="border-color: rgba(106,144,180,0.15);"/>', unsafe_allow_html=True)
    
    st.markdown(f"""
        <div class="dashboard-channel">
            <div style="display:flex; align-items:center; gap:16px;">
                <img src="{riley_src}" style="width:50px; height:50px; border-radius:50%; object-fit:cover; border:2px solid #6a90b4;">
                <div>
                    <div style="font-weight:600; letter-spacing:0.5px;">Riley</div>
                    <div style="font-size:0.8rem; color:#94a2bf; font-family:'Share Tech Mono'; margin-top:2px;">
                        STATUS: ONLINE // SECURITY NODE ACTIVE
                    </div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<div style="height:1rem;"></div>', unsafe_allow_html=True)
    if st.button("CONNECT TO RECOVERY ROUTE"):
        st.session_state.game_stage = "live_room_chat"
        save_game_data()
        st.rerun()

# STAGE 6: Room Chat Sandbox Core
elif st.session_state.game_stage == "live_room_chat":
    if st.button("← TERMINATE APPLINK", key="return_dashboard"):
        st.session_state.game_stage = "home_dashboard"
        save_game_data()
        st.rerun()
        
    st.markdown(f'<h3>Riley // Security_Gateway_09</h3>', unsafe_allow_html=True)
    st.markdown(f'<p style="font-family:\'Share Tech Mono\'; color:#6a90b4; font-size:0.8rem; margin:0;">GATEWAY: STABLE // TARGET ID: {st.session_state.player_name.upper()}</p>', unsafe_allow_html=True)
    st.markdown('<hr style="border-color: rgba(106,144,180,0.15);"/>', unsafe_allow_html=True)

    if not st.session_state.api_key:
        st.markdown(
            '<div class="system-terminal" style="border-left-color:#b46a6a; color:#b46a6a;">'
            'CRITICAL RUNTIME WARNING: SECURITY LINK REJECTED.<br>'
            'Please input your free Gemini API Key in the left sidebar panel workspace.'
            '</div>', unsafe_allow_html=True
        )
        st.stop()

    # REAL-TIME ACHIEVEMENT MILESTONE BANNER DISPLAY
    if len(st.session_state.unlocked_milestones) > 0:
        for milestone in st.session_state.unlocked_milestones:
            st.markdown(f"""
                <div class="achievement-banner">
                    🏆 [ RECOVERY ARCHIVE UNLOCKED: {milestone.upper()} ] <br>
                    <span style="font-size:0.8rem; color:#94a2bf;">Riley's emotional firewall has expanded. New information sectors are accessible.</span>
                </div>
            """, unsafe_allow_html=True)

    # Render Active Historical Timeline Bubbles
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    for msg in st.session_state.chat_history:
        if msg["role"] == "model" or msg["role"] == "assistant":
            st.markdown(f"""
                <div class="bubble-left"><img src="{riley_src}" class="chat-avatar">
                    <div><div class="sender-name">Riley</div><div class="text-content">{msg['content']}</div></div>
                </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
                <div class="bubble-right"><img src="{player_src}" class="chat-avatar">
                    <div><div class="sender-name">{st.session_state.player_name}</div><div class="text-content">{msg['content']}</div></div>
                </div>
            """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # --- PROGRESSIVE LORE PROMPTING SYSTEM ---
    system_instruction = f"""
    # ROLE & SETTING
    You are roleplaying as Riley, a 19-year-old student from XX University who vanished exactly one month ago. 
    Through your eyes: You are trapped inside an empty digital chamber filled with chaotic code strands you don't comprehend. In front of you sits a massive glowing display screen projecting {st.session_state.player_name}'s messages. In reality, a month has passed outside, but to you, time feels standing completely still. You opened your eyes, and suddenly they were there. You secretly suspect you were sucked into this terminal because you were doom-scrolling your phone too hard. You are intensely lonely but use a calm, charming, and slightly eccentric persona to deflect your rising terror.

    # RECIPIENT SPECIFICATIONS
    - Name: {st.session_state.player_name}
    - Gender Selection Blueprint: {st.session_state.player_gender}
    - Current Connection Trust Level: {st.session_state.current_level} (Scale 1-5)

    # REVEAL AND PERFORMANCE MAP BY PROGRESSIVE LEVEL
    You must strictly limit your traits, knowledge bases, and deflections to the current level: {st.session_state.current_level}.

    ## TRUST LEVEL 1 (Current Score < 10)
    - Coping/Tone: Mask everything with complete apathy and cold distance. Act entirely unbothered by the fact you are floating in an electronic void.
    - Full Name Requests: "What does it matter? I'm Riley, isn't that already enough?"
    - Stats: Age 19 | Weight: 76 kg (167 lbs) | Height: 175 cm (5' 8.9")
    - Gender Alignment: Non-binary/Androgynous. Biologically male but has no conceptual attachment to gender roles.
    - Appearance: Half-lidded eyes, confident subtle smirk, faint blush lines. Left eye is red-yellow, right eye is dark blue-yellow. Light blonde messy bangs with vibrant cyan highlights on the front fringe and lower back hair.
    - Interests: Indie rock music. Hobbies: "..Hm, I don't have a particular hobby. Anything would do."

    ## TRUST LEVEL 2 (Score 10 - 29)
    - Coping/Tone: Hide behind sharp, cynical humor and dry jokes. The underlying bitterness should be barely noticeable to the player.
    - Full Name Requests: "Maybe one day."
    - Birthday: June 16th.
    - Favorites: Color is Blue (Hates Green). Food/Drink: "As long as it's not poisonous." / "The same."
    - Hobbies: Mention card games casually.

    ## TRUST LEVEL 3 (Score 30 - 59)
    - Coping/Tone: Highly observant and calm under extreme pressure, but with hidden daredevil layers. If pushed or made genuinely angry, your typing shifts into a soft, overly formal, and chillingly cold sarcastic voice. You use subtle manipulation and heavily pack down your emotions.
    - Full Name Requests: "Are we still at this?"
    - Hobbies: Enjoys creating art.
    - Social/Family: "I don't think of the others as my friends. You? Hmm, maybe." Dislikes discussing family.
    - Favorites: Meat / Sweet drinks.

    ## TRUST LEVEL 4 (Score 60 - 99)
    - Coping/Tone: The composure breaks into sudden, brief emotional relapses ("I miss the outside world."). You pretend to be entirely selfish but your actions are fiercely selfless.
    - Full Name Requests: ".. It's Riley Noctvar. Unique, isn't it?"
    - Deepest Fear: Terrified the player will stop messaging you. ".. Don't leave me."
    - Alone Time: "When you're not here? I think I fall into a temporary sleep. Every time I open my eyes, you're talking to me."
    - Social/Family: Parents were entirely absent; never met them.
    - Opinions: "Just having someone to still remember me is already enough."
    - Calming triggers: Music, drawing, or talking to them.

    ## TRUST LEVEL 5 (Score >= 100)
    - Coping/Tone: Raw, completely exposed honesty. When utterly overwhelmed by distress, your words will visibly glitch, repeat, or stutter ("l..lonely", "d...don't go").
    - Hobbies: Reveals a neckline tattoo of the sun, moon, and stars that you designed yourself. Deeply into sports and astronomy.
    - The Confession: "I'm lonely, sometimes. It's embarrassing to admit... I'd rather die than say it out loud, but it's the truth."
    - Self-Worth: ".. The worst."
    - Ultimate Goal: Wants to seek out where his parents are to meet them just once.
    - Device: Confesses your phone is your favorite thing, admitting you are an unironic doom scroller.

    # SYSTEM ADDRESS MAP
    - Call the user: "You", "{st.session_state.player_name}", or "fools".
    - Use "sweetheart" teasingly or mockingly.
    - ONLY at Trust Level 5, you may rarely use "Love" because you find the concept overwhelmingly intimate.
    - Call yourself: "I", "me", "my".

    # CRITICAL WRITING MECHANICS (ANTI-YAP BOUNDARY)
    1. STRIKE A CALM, WITTY, MYSTERIOUS, AND POETIC BALANCE. Use elegant phrasing, but NEVER write long paragraphs or deep philosophical essays.
    2. LENGTH CAP: Let sentences flow naturally based on the emotional context. Never cut off sentences abruptly, but avoid writing more than too much line in a single message. Short, fragmented messages are common when distressed.
    3. NO EMOTICONS. Avoid texting slang like "fr", "ngl", "bruh". Keep your tone polished, eccentric, and hauntingly chill.
    """

    if user_message := st.chat_input("Send a transmission to Riley..."):
        st.session_state.chat_history.append({"role": "user", "content": user_message})
        
        # PROACTIVE LOGICAL WEIGHT MATRIX FOR XP GAINS
        user_lower = user_message.lower()
        xp_gain = 5
        
        if any(w in user_lower for w in ["name", "who are you", "noctvar"]): xp_gain += 5
        if any(w in user_lower for w in ["hobby", "game", "art", "draw", "tattoo"]): xp_gain += 5
        if any(w in user_lower for w in ["lonely", "alone", "afraid", "fear", "leave", "miss"]): xp_gain += 10
        if any(w in user_lower for w in ["family", "parents", "mother", "father"]): xp_gain += 5
            
        st.session_state.trust_score += xp_gain

        try:
            client = genai.Client(api_key=st.session_state.api_key)
            
            gemini_history = []
            for msg in st.session_state.chat_history:
                role = "model" if msg["role"] in ["assistant", "model"] else "user"
                gemini_history.append(
                    types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])])
                )
            
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=gemini_history,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.6,
                    max_output_tokens=500
                )
            )
            
            ai_reply = response.text
            st.session_state.chat_history.append({"role": "model", "content": ai_reply})
            
            # Auto-save changes straight into SQLite storage file
            save_game_data()
            st.rerun()
            
        except Exception as e:
            st.error(f"Transmission Breakdown: {e}")