import streamlit as st
import time

# --- 1. CONFIGURATION & PLAYER DATABASE ---
st.set_page_config(page_title="IPL Live Draft Board", layout="wide")

if "player_db" not in st.session_state:
    st.session_state.player_db = {
        "Virat Kohli": "Indian", "MS Dhoni": "Indian", "Rohit Sharma": "Indian",
        "Jasprit Bumrah": "Indian", "Suryakumar Yadav": "Indian", "Hardik Pandya": "Indian",
        "Yashasvi Jaiswal": "Indian", "Rinku Singh": "Indian", "David Miller": "Overseas",
        "Rashid Khan": "Overseas", "Jos Buttler": "Overseas", "Heinrich Klaasen": "Overseas",
        "Travis Head": "Overseas", "Glenn Maxwell": "Overseas", "Mitchell Starc": "Overseas"
    }

# --- 2. GAME STATE INITIALIZATION (15 MAX CONCURRENT USERS) ---
if "game_state" not in st.session_state:
    st.session_state.game_state = {
        "teams": {},               # {"MI": {"owner": "Name", "picks": [], "time_left": 360, "skipped_turns": 0}}
        "order": [],               # Snake sequence 
        "current_turn_index": 0,
        "is_paused": False,
        "chat_log": [],
        "ticker": "",
        "master_host": "",         # Screen name of the currently assigned host
        "users_present": set(),    # Keeps track of the active user directory (Up to 15)
        "last_tick_time": time.time()
    }

gs = st.session_state.game_state
current_time = time.time()

# --- 3. DRAFT SEQUENCE HELPER ---
def advance_turn():
    """Moves to the next turn in snake order, skipping vacant teams."""
    gs["current_turn_index"] += 1
    if gs["current_turn_index"] >= len(gs["order"]):
        gs["ticker"] = "🏆 The IPL Draft has officially concluded!"
        return
    
    next_team = gs["order"][gs["current_turn_index"]]
    if not gs["teams"][next_team]["owner"]:
        gs["teams"][next_team]["skipped_turns"] += 1
        gs["chat_log"].append(f"🤖 System: {next_team} is vacant. Turn skipped.")
        advance_turn()

# --- 4. LIVE TIMER ENGINE ---
if gs["order"] and gs["current_turn_index"] < len(gs["order"]) and not gs["is_paused"]:
    active_team = gs["order"][gs["current_turn_index"]]
    if gs["teams"][active_team]["owner"]:
        elapsed = current_time - gs["last_tick_time"]
        gs["teams"][active_team]["time_left"] = max(0, gs["teams"][active_team]["time_left"] - elapsed)
        
        if gs["teams"][active_team]["time_left"] <= 0:
            gs["chat_log"].append(f"⏰ System: {active_team} ran out of time! Auto-skipping.")
            advance_turn()

gs["last_tick_time"] = current_time

# --- 5. SIDEBAR: IDENTITY, ROOM SLOTS & HOST CONTROLS ---
with st.sidebar:
    st.header("👤 Identity & Presence")
    user_name = st.text_input("Enter your screen name:", value="Guest Player", max_chars=15).strip()
    
    # Track room capacity (Max 15)
    if user_name and user_name != "Guest Player":
        if len(gs["users_present"]) < 15 or user_name in gs["users_present"]:
            gs["users_present"].add(user_name)
        else:
            st.error("🚨 Room is full! Max 15 players/spectators reached.")
            st.stop()

    # --- THE HOST BACKDOOR CHECK ---
    # Appending `?admin=true` to your browser URL automatically gives you the crown
    if st.query_params.get("admin") == "true" and gs["master_host"] != user_name:
        gs["master_host"] = user_name
        gs["chat_log"].append(f"👑 Secure Authorization: {user_name} claimed Master Host.")

    st.write(f"**Current Host:** {gs['master_host'] if gs['master_host'] else 'None Assigned'}")
    
    st.markdown("---")
    st.header("🏃 Franchise Registration")
    franchises = ["MI", "CSK", "RCB", "KKR", "RR", "SRH", "DC", "PBKS", "GT", "LSG"]
    
    for team in franchises:
        col1, col2 = st.columns([2, 1])
        t_data = gs["teams"].get(team, {"owner": None, "picks": [], "time_left": 360, "skipped_turns": 0})
        
        col1.write(f"**{team}**: {t_data['owner'] if t_data['owner'] else '🚨 VACANT'}")
        
        if not t_data["owner"] and (team in gs["teams"] or len(gs["teams"]) < 8):
            if col2.button("Join", key=f"join_{team}"):
                if team not in gs["teams"]:
                    gs["teams"][team] = t_data
                gs["teams"][team]["owner"] = user_name
                
                bonus = gs["teams"][team]["skipped_turns"]
                if bonus > 0:
                    gs["chat_log"].append(f"🎉 {user_name} claimed {team} and has {bonus + 1} catch-up picks!")
                else:
                    gs["chat_log"].append(f"🎮 {user_name} is running {team}")
                st.rerun()
                
        elif t_data["owner"] == user_name:
            if col2.button("Leave", key=f"leave_{team}"):
                gs["teams"][team]["owner"] = None
                gs["chat_log"].append(f"🏃 {user_name} left {team}. Roster is vacant.")
                st.rerun()

    # --- 🛡️ EXCLUSIVE POWER PANEL ---
    if user_name == gs["master_host"] and gs["master_host"] != "":
        st.markdown("---")
        st.header("🛡️ Host Administration")
        
        if st.button("⏸️ Pause / ▶️ Resume Draft", use_container_width=True):
            gs["is_paused"] = not gs["is_paused"]
            status = "PAUSED" if gs["is_paused"] else "RESUMED"
            gs["chat_log"].append(f"🛡️ Host {user_name} has {status} the draft.")
            st.rerun()
            
        # PASS HOST CONTROL TO ANYONE ELSE IN THE ROOM
        available_successors = [u for u in gs["users_present"] if u != user_name]
        if available_successors:
            new_host = st.selectbox("Pass Host Crown To:", options=[None] + available_successors)
            if new_host and st.button("Transfer Crown"):
                gs["master_host"] = new_host
                gs["chat_log"].append(f"👑 Host Transfer: {user_name} passed host privileges to {new_host}.")
                st.rerun()

        kick_choice = st.selectbox("Kick franchise leader:", options=[None] + list(gs["teams"].keys()))
        if kick_choice and st.button("Kick Player"):
            if gs["teams"][kick_choice]["owner"]:
                old_owner = gs["teams"][kick_choice]["owner"]
                gs["teams"][kick_choice]["owner"] = None
                gs["chat_log"].append(f"⚡ Host kicked {old_owner} from {kick_choice}.")
                st.rerun()
                
        time_target = st.selectbox("Select team to gift time:", options=list(gs["teams"].keys()))
        mins_to_add = st.number_input("Minutes to add:", min_value=1, max_value=10, value=2)
        if st.button("Gift Extra Time"):
            if time_target:
                gs["teams"][time_target]["time_left"] += (mins_to_add * 60)
                gs["chat_log"].append(f"🎁 Host added {mins_to_add} minutes to {time_target}'s pool.")
                st.rerun()

# --- 6. MAIN DISPLAY & GLOBAL TIMERS BOARD ---
st.title("🏏 IPL Quick-Draft Arena")

if len(gs["teams"]) >= 8 and not gs["order"]:
    playing_teams = list(gs["teams"].keys())
    snake_order = []
    for r in range(1, 13):
        snake_order.extend(playing_teams if r % 2 != 0 else reversed(playing_teams))
    gs["order"] = snake_order
    gs["chat_log"].append("🚀 8 franchises locked. Draft engine initialized.")

if gs["ticker"]:
    st.info(gs["ticker"])

# --- TRANSPARENT TIME TRACKING MATRIX ---
st.subheader("⏱️ Live Pool Status (Visible to Everyone)")
timer_cols = st.columns(min(len(gs["teams"]), 8) if len(gs["teams"]) > 0 else 1)
for idx, (t_name, t_info) in enumerate(gs["teams"].items()):
    with timer_cols[idx % min(len(gs["teams"]), 8)]:
        tmins = int(t_info["time_left"] // 60)
        tsecs = int(t_info["time_left"] % 60)
        st.metric(label=f"{t_name} ({t_info['owner'] if t_info['owner'] else 'Vacant'})", value=f"{tmins}m {tsecs}s")

st.markdown("---")

# Active Drafting Logic
if gs["order"] and gs["current_turn_index"] < len(gs["order"]):
    current_team = gs["order"][gs["current_turn_index"]]
    current_data = gs["teams"][current_team]
    
    st.subheader(f"Current Turn: 🌟 **{current_team}** ({current_data['owner'] if current_data['owner'] else 'Vacant'})")
    if current_data["skipped_turns"] > 0:
        st.warning(f"🔄 Catch-up mode: This team has {current_data['skipped_turns']} skipped turns remaining.")

    # 2-Letter Gatekeeper
    search_input = st.text_input("Search Player (Type 2+ letters to begin):", value="").strip()
    
    if len(search_input) >= 2:
        filtered_list = [p for p in st.session_state.player_db.keys() if p.lower().startswith(search_input.lower())]
        selected_player = st.selectbox("Matches found in Database:", options=["-- Select Player --"] + filtered_list)
    else:
        st.write("ℹ️ *Dropdown hidden. Enter at least 2 letters.*")
        selected_player = "-- Select Player --"

    if user_name == current_data["owner"]:
        if gs["is_paused"]:
            st.warning("⚠️ The draft is currently paused by the host.")
        elif selected_player != "-- Select Player --":
            if st.button("Lock Draft Pick 🔒", use_container_width=True):
                already_taken = any(selected_player in t["picks"] for t in gs["teams"].values())
                
                if already_taken:
                    st.error("⛔ Player already drafted!")
                else:
                    p_type = st.session_state.player_db[selected_player]
                    overseas_count = sum(1 for p in current_data["picks"] if st.session_state.player_db[p] == "Overseas")
                    
                    if p_type == "Overseas" and overseas_count >= 4:
                        st.error("⛔ You cannot have more than 4 Overseas players.")
                    else:
                        current_data["picks"].append(selected_player)
                        gs["ticker"] = f"📢 {current_team} drafted {selected_player} ({p_type})!"
                        gs["chat_log"].append(f"🏏 {current_team}: {selected_player} ({p_type})")
                        
                        if current_data["skipped_turns"] > 0:
                            current_data["skipped_turns"] -= 1
                        else:
                            advance_turn()
                        st.rerun()
else:
    if not gs["order"]:
        st.warning("⏳ Waiting for 8 teams to check into the lobby via the sidebar.")

# --- 7. CHATROOM & ROSTERS ---
st.markdown("---")
col_chat, col_rosters = st.columns([4, 5])

with col_chat:
    st.subheader("💬 Active Room Chat")
    with st.form("chat_box", clear_on_submit=True):
        msg = st.text_input("Message:", placeholder="Type trash talk here...")
        if st.form_submit_button("Send") and msg.strip():
            gs["chat_log"].append(f"[{user_name}]: {msg.strip()}")
            st.rerun()
    st.text_area("Room Dialogue", value="\n".join(gs["chat_log"][-15:]), height=250, disabled=True)

with col_rosters:
    st.subheader("📋 Roster Layouts")
    for t_name, t_info in gs["teams"].items():
        os_cnt = sum(1 for p in t_info["picks"] if st.session_state.player_db[p] == "Overseas")
        ind_cnt = len(t_info["picks"]) - os_cnt
        st.markdown(f"**{t_name}** ({t_info['owner'] if t_info['owner'] else 'Vacant'}) — *🇮🇳 {ind_cnt} | ✈️ {os_cnt}/4*")
        st.write(f"Squad: {', '.join(t_info['picks']) if t_info['picks'] else 'None'}")
        st.markdown("---")

# Room connection monitor sync
time.sleep(1)
st.rerun()
