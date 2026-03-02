import streamlit as st
import psutil
import pandas as pd
import time
import platform
from datetime import datetime

# 1. Page Configuration
st.set_page_config(page_title="SYSTEM MONITOR", layout="wide", page_icon="🌐")

# 2. Custom CSS for Cyberpunk Theme
st.markdown("""
    <style>
    .main { background-color: #0E1117; color: #00FFC3; }
    .stMetric { 
        background-color: #161B22; 
        border: 1px solid #00FFC3; 
        padding: 15px; 
        border-radius: 15px; 
        box-shadow: 0 0 10px #00FFC3;
    }
    h1, h2, h3 { color: #00FFC3 !important; text-shadow: 0 0 10px #00FFC3; }
    div[data-testid="stExpander"] { border: 1px solid #00FFC3; border-radius: 10px; background-color: #161B22; }
    .stInfo { background-color: #161B22; color: #00FFC3; border: 1px solid #00FFC3; }
    </style>
    """, unsafe_allow_html=True)

def get_size(bytes, suffix="B"):
    """Scales bytes to their proper format."""
    factor = 1024
    for unit in ["", "K", "M", "G", "T", "P"]:
        if bytes < factor:
            return f"{bytes:.2f}{unit}{suffix}"
        bytes /= factor

# 3. UI Header
st.title("📟 Real-Time System Health Monitoring")
st.markdown("---")

# 4. Sidebar Controls
st.sidebar.header("📡 TERMINAL CONTROLS")
refresh_rate = st.sidebar.slider("SYNC INTERVAL (s)", 1, 10, 3)
run_monitor = st.sidebar.toggle("Activate Live Monitoring", value=True)
st.sidebar.markdown("---")

# 5. Core Architecture (Static-ish info)
with st.expander("📂 CORE ARCHITECTURE DETAILS", expanded=True):
    col_arch1, col_arch2, col_arch3 = st.columns(3)
    
    boot_time_timestamp = psutil.boot_time()
    bt = datetime.fromtimestamp(boot_time_timestamp)

    with col_arch1:
        st.markdown(f"**OS:** `{platform.system()} {platform.release()}`")
        st.markdown(f"**MACHINE:** `{platform.machine()}`")
        uptime_placeholder = st.empty() 
    with col_arch2:
        st.markdown(f"**CORES:** `{psutil.cpu_count(logical=False)} PHYSICAL` / `{psutil.cpu_count(logical=True)} LOGICAL`")
        # Cloud servers might report 0.00MHz; adding a fallback
        freq = psutil.cpu_freq()
        freq_val = f"{freq.max:.2f}MHz" if freq else "N/A"
        st.markdown(f"**FREQ:** `{freq_val}`")
        st.markdown(f"**BOOT TIME:** `{bt.strftime('%Y-%m-%d %H:%M:%S')}`")
    with col_arch3:
        # Simplified processor info for cloud compatibility
        st.markdown(f"**CPU:** `{platform.processor() or 'Generic Cloud CPU'}`")
        battery_status_placeholder = st.empty() 

# 6. Live Telemetry Placeholders
st.subheader("📊 LIVE TELEMETRY")
m1, m2, m3, m4 = st.columns(4)
cpu_m, ram_m, bat_m, net_m = m1.empty(), m2.empty(), m3.empty(), m4.empty()
chart_container = st.empty()

st.markdown("---")
disk_col, net_col = st.columns(2)
disk_placeholder = disk_col.empty()
net_placeholder = net_col.empty()

st.markdown("---")
st.subheader("🕵️ DEEP-DIVE SYSTEM ANALYTICS")
proc_placeholder = st.empty() 

# 7. Session State Initialization
if 'history' not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=['Time', 'CPU', 'RAM'])

# 8. Main Logic Logic
if run_monitor:
    curr_time_str = datetime.now().strftime("%H:%M:%S")
    
    # Update Uptime
    uptime = datetime.now() - bt
    uptime_str = f"{uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds // 60) % 60}m"
    uptime_placeholder.markdown(f"**UPTIME:** `{uptime_str}`")

    # Battery
    battery = psutil.sensors_battery()
    if battery:
        status = "Charging" if battery.power_plugged else "Discharging"
        battery_status_placeholder.markdown(f"**BATTERY STATUS:** `{status}` ({battery.percent}%)")
    else:
        battery_status_placeholder.markdown("**BATTERY STATUS:** `N/A (Server/Desktop)`")

    # Core Metrics
    cpu_usage = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory()
    net_io = psutil.net_io_counters()
    
    cpu_m.metric("CPU LOAD", f"{cpu_usage}%")
    ram_m.metric("MEM USAGE", f"{ram.percent}%", f"{get_size(ram.available)} AVAIL")
    
    bat_p = battery.percent if battery else 0
    bat_m.metric("ENERGY", f"{bat_p}%", "CLOUD" if not battery else ("SYNCED" if battery.power_plugged else "MOBILE"))
    net_m.metric("NETWORK", f"{get_size(net_io.bytes_sent)} ↑", f"{get_size(net_io.bytes_recv)} ↓")

    # Update Charts
    new_data = pd.DataFrame({'Time': [curr_time_str], 'CPU': [cpu_usage], 'RAM': [ram.percent]})
    st.session_state.history = pd.concat([st.session_state.history, new_data]).tail(20)
    chart_container.area_chart(st.session_state.history.set_index('Time'))

    # Storage Data
    with disk_placeholder.container():
        st.subheader("💾 STORAGE NODES")
        try:
            partitions = psutil.disk_partitions()
            part_data = [{"Node": p.device, "Total": get_size(psutil.disk_usage(p.mountpoint).total), "Load": f"{psutil.disk_usage(p.mountpoint).percent}%"} for p in partitions]
            st.dataframe(pd.DataFrame(part_data), use_container_width=True)
        except:
            st.info("Disk access restricted on this server.")

    # Processes
    with proc_placeholder.container():
        procs = []
        for p in psutil.process_iter(['name', 'cpu_percent', 'memory_percent']):
            try: procs.append(p.info)
            except: pass
        top_df = pd.DataFrame(procs).sort_values(by='cpu_percent', ascending=False).head(5)
        st.dataframe(top_df, use_container_width=True)

    # Rerun logic to keep it live
    time.sleep(refresh_rate)
    st.rerun()
else:
    st.info("Monitoring is paused. Toggle 'Activate Live Monitoring' in the sidebar to start.")
