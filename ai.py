import streamlit as st
import pandas as pd
import numpy as np
import time
import sqlite3
import random
import altair as alt

# --- 0. CSS & Styling ---
def local_css(file_name):
    """Loads and applies local CSS file."""
    try:
        with open(file_name) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning(f"Warning: '{file_name}' not found. UI styling may be missing.")

local_css("style.css")  # Now loading CSS from the external file

# --- 1. CONFIGURATION & DATA LOADING ---
DB_FILE = 'onboarding_db.db'
CSV_FILE = 'training_data.csv'
ONBOARDING_STAGES = {}

def load_onboarding_stages():
    global ONBOARDING_STAGES
    try:
        # NOTE: Mocking stages as the CSV is not provided.
        FIVE_MILESTONES = {
            1: {"name": "Contract & Compliance", "action": "Confirm Contract Review", "topic": "Legal Documents & Terms"},
            2: {"name": "Tool Access & Setup", "action": "Confirm Tools Provisioned", "topic": "Slack, Portal, and Logins"},
            3: {"name": "Core Product Training", "action": "Finish Course", "topic": "Product Knowledge & Certification"},
            4: {"name": "Launch Readiness Review", "action": "Submit Readiness Check", "topic": "Marketing & Sales Strategy"},
            5: {"name": "Initial Order Placement", "action": "Place First Order", "topic": "Logistics & Payment Terms"},
        }
        
        stages = {}
        total_steps = len(FIVE_MILESTONES)
        for step_num, milestone in FIVE_MILESTONES.items():
            percent = int((step_num / total_steps) * 100)
            
            # Simplified mock for module content 
            summary_points = [
                f"**Summary of all original lessons related to {milestone['topic']}**:",
                "- Review all legal clauses carefully.",
                "- Key contact for this is **Jane Doe** at jane@vendor.com"
            ]
            if step_num == 3:
                summary_points.extend(["- Certification exam must be passed at 90% or higher.", "- Course duration is 4 hours."])


            stages[step_num] = {
                "name": milestone["name"], 
                "percent": percent, 
                "action": milestone["action"], 
                "topic": milestone["topic"],
                "module_content": {
                    "title": f"Module {step_num}: {milestone['name']}",
                    "microlearning": summary_points
                }
            }
        
        ONBOARDING_STAGES = stages
        return True
        
    except Exception as e:
        st.error(f"Error loading training data: {e}")
        return False

if not load_onboarding_stages():
    st.warning("Could not load data. Using minimum mocked milestones.")

# --- MOCK DATA ---
MOCK_DISTRIBUTORS = [
    {"id": "D-NY-101", "name": "Global Tech NYC", "city": "New York", "email": "distributor@gt.com", "last_action_days_ago": 7, "chat_sessions": 12, "avg_pms": 65, "status": "In Progress"},
    {"id": "D-BER-205", "name": "Euro Connect Berlin", "city": "Berlin", "email": "berlin@ec.com", "last_action_days_ago": 2, "chat_sessions": 2, "avg_pms": 85, "status": "Pending Contract"},
    {"id": "D-TOK-312", "name": "Pacific Sales Tokyo", "city": "Tokyo", "email": "tokyo@ps.com", "last_action_days_ago": 0, "chat_sessions": 25, "avg_pms": 100, "status": "Complete"},
    {"id": "D-NY-440", "name": "Coastal Dist. NY", "city": "New York", "email": "coastal@cd.com", "last_action_days_ago": 15, "chat_sessions": 0, "avg_pms": 40, "status": "Tool Delay"},
]

TOOL_LINKS = {
    "Contract": "https://secure-esign.vendor.com/agreement",
    "Slack": "https://slack.com/vendor-invite-free",
    "Portal": "https://portal.vendor.com/login?temp_pass=ABCD123",
    "Training": "https://notion.so/vendor-academy-course",
}

# --- DATABASE FUNCTIONS ---
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            distributor_step INTEGER DEFAULT 1
        )
    ''')
    # Seed mock data
    for mock_dist in MOCK_DISTRIBUTORS:
        try:
            c.execute("INSERT OR IGNORE INTO users (email, password, name, role, distributor_step) VALUES (?, ?, ?, ?, ?)",
                      (mock_dist['email'], "password123", mock_dist['name'], 'distributor', 1))
        except Exception:
            pass
    
    try:
        c.execute("INSERT OR IGNORE INTO users (email, password, name, role, distributor_step) VALUES (?, ?, ?, ?, ?)",
                  ("vendor@test.com", "vendorpass", "A. Vendor Manager", 'vendor', 0))
    except Exception:
        pass
        
    conn.commit()
    conn.close()

init_db()

def register_user(email, password, name, role):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        default_step = 1 if role == 'distributor' else 0
        c.execute("INSERT INTO users (email, password, name, role, distributor_step) VALUES (?, ?, ?, ?, ?)",
                  (email, password, name, role, default_step))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def authenticate_user(email, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT email, name, role, distributor_step FROM users WHERE email=? AND password=?", (email, password))
    user_data = c.fetchone()
    conn.close()
    if user_data:
        return {
            "email": user_data[0],
            "name": user_data[1],
            "role": user_data[2],
            "distributor_step": user_data[3]
        }
    return None

def update_distributor_step_in_db(email, new_step):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE users SET distributor_step = ? WHERE email = ?", (new_step, email))
    conn.commit()
    conn.close()

# --- SESSION MANAGEMENT ---
def initialize_session_state():
    if 'logged_in' not in st.session_state: st.session_state.logged_in = False
    if 'user_role' not in st.session_state: st.session_state.user_role = None
    if 'user_name' not in st.session_state: st.session_state.user_name = None
    if 'user_email' not in st.session_state: st.session_state.user_email = None
    if 'auth_mode' not in st.session_state: st.session_state.auth_mode = 'login'
    if 'distributor_step' not in st.session_state: st.session_state.distributor_step = 0
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = [{"role": "agent", "content": "Hello! I am your AI Onboarding Agent. Ask me anything."}]

# --- LOGIN & LOGOUT ---
def handle_login(email, password):
    user_data = authenticate_user(email, password)
    if user_data:
        st.session_state.logged_in = True
        st.session_state.user_role = user_data["role"]
        st.session_state.user_name = user_data["name"]
        st.session_state.user_email = user_data["email"]
        st.session_state.distributor_step = user_data["distributor_step"] if user_data["role"] == 'distributor' else 0
        st.success(f"Welcome back, {st.session_state.user_name}!")
        time.sleep(1)
        st.rerun()
    else:
        st.error("Invalid email or password.")

def handle_logout():
    for key in ['logged_in', 'user_role', 'user_name', 'user_email', 'distributor_step', 'chat_history']:
        if key in st.session_state: del st.session_state[key]
    st.toast("Logged out successfully.", icon='👋')
    time.sleep(1)
    st.rerun()

# --- DISTRIBUTOR VIEW ---
def simulate_llm_api_call(user_prompt):
    current_step_num = st.session_state.distributor_step
    max_steps = len(ONBOARDING_STAGES)
    current_module_title = ONBOARDING_STAGES.get(current_step_num, {'module_content': {'title': 'Completed'}})['module_content']['title']
    if "contract" in user_prompt.lower():
        return "The Distributor Contract is a **5-year exclusive agreement**."
    elif "slack" in user_prompt.lower() or "portal" in user_prompt.lower() or "access" in user_prompt.lower():
        return "Tool access is in Module 2. Slack invites are valid 48 hours."
    elif "training" in user_prompt.lower():
        return "Complete Core Product Certification with minimum 90%."
    elif "payment" in user_prompt.lower():
        return "Payment terms are **Net 30**."
    else:
        return f"Refer to current module: **{current_module_title}** or ask a specific question."

def distributor_view():
    st.title(f"🤖 Welcome, {st.session_state.user_name}! Guided Onboarding")
    col_flow, col_chat = st.columns([2,1])
    current_step_num = st.session_state.distributor_step
    max_steps = len(ONBOARDING_STAGES)

    with col_flow:
        st.subheader("🚀 Onboarding Flow Tracker")
        if current_step_num > max_steps:
            st.success("***All steps completed!***")
        else:
            st.markdown(f"***Step {current_step_num} of {max_steps}***")
        progress_value = ONBOARDING_STAGES.get(current_step_num, {'percent':100})['percent']/100.0
        st.progress(progress_value)
        st.markdown("---")
        st.markdown("### 🧠 AI Agent Guidance")
        
        # *** START CSS WRAPPER: module-box ***
        st.markdown("<div class='module-box'>", unsafe_allow_html=True)
        if current_step_num in ONBOARDING_STAGES:
            content = ONBOARDING_STAGES[current_step_num]['module_content']
            st.markdown(f"***{content['title']}***")
            col_list = st.columns(2)
            for i, item in enumerate(content['microlearning']):
                col_list[i % 2].markdown(f"• {item}")
        st.markdown("</div>", unsafe_allow_html=True)
        # *** END CSS WRAPPER: module-box ***
        
        st.markdown("---")
        
        # Step Tracker with CSS classes
        for step_num, step_data in ONBOARDING_STAGES.items():
            
            # Determine CSS class for the step
            step_class = 'completed-step' if step_num < current_step_num else ('current-step' if step_num == current_step_num else '')
            
            # *** START CSS WRAPPER: step-item ***
            st.markdown(f"<div class='step-item {step_class}'>", unsafe_allow_html=True)
            col1, col2 = st.columns([1,4])
            with col1: 
                st.write("✅" if step_num<current_step_num else ("▶️" if step_num==current_step_num else "⬜"))
            with col2:
                if step_num<current_step_num: 
                    st.markdown(f"~~**{step_data['name']}**~~")
                elif step_num==current_step_num:
                    st.markdown(f"**Step {step_num}: {step_data['name']}**")
                    if st.button(step_data['action'], key=f"btn_{step_num}"):
                        simulate_step_completion(step_num)
                else:
                    st.write(f"Step {step_num}: {step_data['name']}")
            st.markdown("</div>", unsafe_allow_html=True)
            # *** END CSS WRAPPER: step-item ***

    with col_chat:
        st.subheader("💬 Training Q&A Chatbot")
        
        # *** START CSS WRAPPER: chat-container ***
        st.markdown("<div class='chat-container'>", unsafe_allow_html=True)
        for message in st.session_state.chat_history:
            if message["role"] == "user":
                # Use custom CSS class for user messages
                st.markdown(f"<div class='chat-message-user'>{message['content']}</div>", unsafe_allow_html=True)
            else:
                # Use custom CSS class for agent messages
                st.markdown(f"<div class='chat-message-agent'>{message['content']}</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        # *** END CSS WRAPPER: chat-container ***

        # This chat input is outside the scrollable container
        if prompt := st.chat_input("Ask a question..."):
            st.session_state.chat_history.append({"role":"user","content":prompt})
            st.rerun() 

        if st.session_state.chat_history[-1]['role'] == 'user':
            prompt = st.session_state.chat_history[-1]['content']
            with st.spinner("AI Agent is responding..."):
                response = simulate_llm_api_call(prompt)
                time.sleep(1)
                st.session_state.chat_history.append({"role":"agent","content":response})
                st.rerun()


def simulate_step_completion(step_num):
    max_steps = len(ONBOARDING_STAGES)
    new_step = step_num+1
    if st.session_state.user_role=='distributor':
        update_distributor_step_in_db(st.session_state.user_email,new_step)
    st.session_state.distributor_step=new_step
    st.toast(f"Milestone {step_num} Completed! Proceeding to the next step.", icon="🎉")
    time.sleep(0.5)
    st.rerun()

# --- VENDOR VIEW (ENHANCED) ---
def calculate_pms(distributor):
    max_steps = len(ONBOARDING_STAGES)
    if distributor['current_step']>max_steps: return 100
    # Enhanced calculation for Proprietary Momentum Score (PMS)
    score = 95 - distributor['last_action_days_ago']*3 + distributor['chat_sessions']*0.5 + distributor['current_step'] * 2
    return max(10,min(100,int(score)))

def fetch_distributor_progress():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT email,name,distributor_step FROM users WHERE role='distributor'")
    db_distributors = c.fetchall()
    conn.close()
    distributors_list=[]
    for email,name,current_step in db_distributors:
        # Match with mock data for additional context (city, chat sessions, etc.)
        match=next((d for d in MOCK_DISTRIBUTORS if d['email']==email),None)
        distributors_list.append({
            "id": match['id'] if match else f"D-AUTO-{random.randint(100,999)}",
            "name": name,
            "city": match['city'] if match else random.choice(['Virtual','London','San Jose']),
            "email": email,
            "current_step": current_step,
            "last_action_days_ago": match['last_action_days_ago'] if match else random.randint(0,30),
            "chat_sessions": match['chat_sessions'] if match else random.randint(0,10),
            "avg_pms": match['avg_pms'] if match else 0,
            "status": "Complete" if current_step>len(ONBOARDING_STAGES) else (match['status'] if match else "In Progress")
        })
    return distributors_list

def vendor_view():
    st.title("🚀 Vendor Cockpit: Distributor Onboarding Dashboard")
    st.subheader(f"Hello, {st.session_state.user_name}")
    st.markdown("---")
    
    # 1. Load and prepare data
    data = fetch_distributor_progress()
    df = pd.DataFrame(data)
    max_steps = len(ONBOARDING_STAGES)
    df['Progress %'] = df['current_step'].apply(lambda s: ONBOARDING_STAGES.get(s,{'percent':100})['percent'] if s<=max_steps else 100)
    df['PMS'] = df.apply(calculate_pms,axis=1) 
    df['Current Step Name'] = df['current_step'].apply(lambda s: ONBOARDING_STAGES.get(s,{'name':'Complete'})['name'] if s<=max_steps else 'Complete')
    
    # --- Metrics Section ---
    st.markdown("### Performance Overview")
    total=len(df)
    completed=len(df[df['current_step']>max_steps])
    in_progress=total-completed
    avg_progress=df['Progress %'].mean()
    avg_pms=df['PMS'].mean()
    
    col1,col2,col3,col4,col5=st.columns(5)
    
    col1.metric("Total Distributors", total, help="Total number of distributors in the system.")
    col2.metric("Completed Onboarding", completed, delta=f"{completed/total*100:.0f}%", help="Distributors who have finished all steps.")
    col3.metric("Actively Onboarding", in_progress, help="Distributors currently in the onboarding flow.")
    col4.metric("Avg Progress %",f"{avg_progress:.1f}%", help="Average completion percentage across all distributors.")
    col5.metric("Avg Momentum Score",f"{avg_pms:.1f}", help="Proprietary Momentum Score (PMS) indicating engagement and speed.")
    
    st.markdown("---")
    
    # --- Interactive Chart ---
    st.markdown("### Progress & Engagement Analysis")
    chart_col1, chart_col2 = st.columns([1,1])
    
    with chart_col1:
        st.markdown("##### Progress by City")
        chart_data = df.groupby('city')['Progress %'].mean().reset_index()
        chart = alt.Chart(chart_data).mark_bar().encode(
            x=alt.X('city', sort='y', title='City'),
            y=alt.Y('Progress %', title='Avg Progress %'),
            tooltip=['city', alt.Tooltip('Progress %', format='.1f')],
            color=alt.Color('city', legend=None)
        ).properties(
            height=300
        ).interactive()
        st.altair_chart(chart, use_container_width=True)

    with chart_col2:
        st.markdown("##### Momentum vs. Chat Sessions")
        scatter = alt.Chart(df).mark_circle(size=60).encode(
            x=alt.X('chat_sessions', title='Chat Sessions'),
            y=alt.Y('PMS', title='Momentum Score'),
            color='Current Step Name',
            tooltip=['name', 'city', 'Current Step Name', 'PMS', 'chat_sessions']
        ).properties(
            height=300
        ).interactive()
        st.altair_chart(scatter, use_container_width=True)

    st.markdown("---")
    
    # --- Filter and Data Table ---
    st.markdown("### Detailed Distributor Tracker")
    
    status_filter = st.multiselect(
        "Filter by Status:",
        options=df['status'].unique(),
        default=df['status'].unique()
    )
    
    filtered_df = df[df['status'].isin(status_filter)]
    
    # Display table
    display_df=filtered_df[['name','city','Current Step Name','Progress %','PMS','chat_sessions','last_action_days_ago','status']].copy()
    display_df.rename(columns={'name':'Distributor','Current Step Name':'Current Milestone','chat_sessions':'Chats','last_action_days_ago':'Days Inactive'}, inplace=True)
    display_df=display_df.sort_values(by='PMS',ascending=False)
    
    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Progress %": st.column_config.ProgressColumn(
                "Progress %",
                format="%d%%",
                min_value=0,
                max_value=100,
            ),
            "PMS": st.column_config.NumberColumn(
                "Momentum Score",
                help="Proprietary score based on activity and progress.",
                format="%d",
            ),
            "Chats": "Chat Sessions",
            "Days Inactive": "Days Since Last Action"
        }
    )

    # Export Button
    @st.cache_data
    def convert_df_to_csv(df):
        return df.to_csv().encode('utf-8')

    csv = convert_df_to_csv(display_df)
    st.download_button(
        label="Download Data as CSV",
        data=csv,
        file_name='distributor_tracker.csv',
        mime='text/csv',
        key='download-csv'
    )


# --- AUTHENTICATION PAGE ---
def login_page():
    st.title("🔒 AI Onboarding Agent Portal")
    if st.session_state.auth_mode=='login':
        st.subheader("Sign In")
        if st.button("Need to Register?", key="switch_to_register"):
            st.session_state.auth_mode='register'
            st.rerun()
        with st.form("login_form"):
            email = st.text_input("Email", value="vendor@test.com") 
            password = st.text_input("Password", type="password", value="vendorpass") 
            st.markdown("_Use 'vendor@test.com' / 'vendorpass' to test the Vendor View_")
            submitted = st.form_submit_button("Log In")
            if submitted:
                if email and password: handle_login(email,password)
                else: st.error("Enter email and password")
    else:
        st.subheader("New User Registration")
        if st.button("Already Registered?", key="switch_to_login"):
            st.session_state.auth_mode='login'
            st.rerun()
        with st.form("register_form"):
            name = st.text_input("Full Name / Company Name")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            role = st.radio("Account Type", ['Distributor','Vendor'])
            submitted = st.form_submit_button("Register")
            if submitted:
                if name and email and password:
                    role_str=role.lower()
                    success=register_user(email,password,name,role_str)
                    if success:
                        st.success("Registered successfully! Log in now.")
                        st.session_state.auth_mode='login'
                        st.rerun()
                    else: st.error("Email already registered.")
                else: st.error("All fields are required.")

# --- MAIN APP ---
initialize_session_state()

if not st.session_state.logged_in:
    login_page()
else:
    st.sidebar.button("Logout", on_click=handle_logout)
    if st.session_state.user_role=='distributor':
        distributor_view()
    elif st.session_state.user_role=='vendor':
        vendor_view()