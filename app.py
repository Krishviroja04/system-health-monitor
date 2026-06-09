import streamlit as st
import psutil
import pandas as pd
import time
import platform
from datetime import datetime
#title
st.set_page_config(page_title="SYSTEM MONITOR", layout="wide", page_icon="🌐")
#css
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

# UI start
st.title("📟 Real-Time System Health Monitoring")#header
st.markdown("---")

#SIDEBAR 
st.sidebar.header("📡 TERMINAL CONTROLS")
refresh_rate = st.sidebar.slider("SYNC INTERVAL (s)", 1, 10, 3)
st.sidebar.markdown("---")

#Basic details
with st.expander("📂 CORE ARCHITECTURE DETAILS", expanded=True):
    col_arch1, col_arch2, col_arch3 = st.columns(3)
    
    # startup time
    boot_time_timestamp = psutil.boot_time()
    bt = datetime.fromtimestamp(boot_time_timestamp)

    with col_arch1:
        st.markdown(f"**OS:** `{platform.system()} {platform.release()}`")
        st.markdown(f"**MACHINE:** `{platform.machine()}`")
        # Time when system started
        uptime_placeholder = st.empty() 
    with col_arch2:
        st.markdown(f"**CORES:** `{psutil.cpu_count(logical=False)} PHYSICAL` / `{psutil.cpu_count(logical=True)} LOGICAL`")
        st.markdown(f"**FREQ:** `{psutil.cpu_freq().max:.2f}MHz`")
        st.markdown(f"**BOOT TIME:** `{bt.strftime('%Y-%m-%d %H:%M:%S')}`")
    with col_arch3:
        st.markdown(f"**CPU:** `{platform.processor()}`")
        #battry status
        battery_status_placeholder = st.empty() 

#live bar
st.subheader("📊 LIVE TELEMETRY")
m1, m2, m3, m4 = st.columns(4)
cpu_m, ram_m, bat_m, net_m = m1.empty(), m2.empty(), m3.empty(), m4.empty()
chart_container = st.empty()

#storage and network
st.markdown("---")
disk_col, net_col = st.columns(2)
disk_placeholder = disk_col.empty()
net_placeholder = net_col.empty()

# Deep-dive details
st.markdown("---")
st.subheader("🕵️ DEEP-DIVE SYSTEM ANALYTICS")
proc_placeholder = st.empty() 

# --- NEW SECTION: NETWORK SOCKETS & DISK I/O ---
st.markdown("---")
io_col, socket_col = st.columns(2)
io_placeholder = io_col.empty()
socket_placeholder = socket_col.empty()

# Initialize Session States
if 'history' not in st.session_state:
    st.session_state.history = pd.DataFrame(columns=['Time', 'CPU', 'RAM'])
if 'last_io' not in st.session_state:
    st.session_state.last_io = psutil.disk_io_counters()
if 'last_time' not in st.session_state:
    st.session_state.last_time = time.time()

# --- MAIN REFRESH LOOP ---
while True:
    curr_time_str = datetime.now().strftime("%H:%M:%S")
    now = time.time()
    time_delta = now - st.session_state.last_time
    
    # 0. Update Real-Time Architecture Info
    uptime = datetime.now() - bt
    uptime_str = f"{uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds // 60) % 60}m"
    uptime_placeholder.markdown(f"**UPTIME:** `{uptime_str}`")

    battery = psutil.sensors_battery()
    if battery:
        status = "Charging" if battery.power_plugged else "Discharging"
        battery_status_placeholder.markdown(f"**BATTERY STATUS:** `{status}` ({battery.percent}%)")
    else:
        battery_status_placeholder.markdown("**BATTERY STATUS:** `N/A (Desktop)`")

    # 1. Update Core Telemetry
    cpu_usage = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory()
    net_io = psutil.net_io_counters()
    disk_io = psutil.disk_io_counters()
    
    cpu_m.metric("CPU LOAD", f"{cpu_usage}%")
    ram_m.metric("MEM USAGE", f"{ram.percent}%", f"{get_size(ram.available)} AVAIL")
    
    bat_p = battery.percent if battery else 0
    bat_m.metric("ENERGY", f"{bat_p}%", "SYNCED" if battery and battery.power_plugged else "MOBILE")
    net_m.metric("D-LINK", f"{get_size(net_io.bytes_sent)} ↑", f"{get_size(net_io.bytes_recv)} ↓")

    # 2. Update Performance Charts
    new_data = pd.DataFrame({'Time': [curr_time_str], 'CPU': [cpu_usage], 'RAM': [ram.percent]})
    st.session_state.history = pd.concat([st.session_state.history, new_data]).tail(30)
    chart_container.area_chart(st.session_state.history.set_index('Time'))

    # 3. Storage Nodes
    with disk_placeholder.container():
        st.subheader("💾 STORAGE NODES")
        partitions = psutil.disk_partitions()
        part_data = [{"Node": p.device, "Total": get_size(psutil.disk_usage(p.mountpoint).total), "Load": f"{psutil.disk_usage(p.mountpoint).percent}%"} for p in partitions if 'fixed' in p.opts or 'cdrom' not in p.opts]
        st.dataframe(pd.DataFrame(part_data), use_container_width=True)

    # 4. Network Interfaces
    with net_placeholder.container():
        st.subheader("🌐 NETWORK INTERFACES")
        if_stats = psutil.net_if_stats()
        if_data = [{"Interface": n, "State": "ACTIVE" if s.isup else "OFFLINE", "Bandwidth": f"{s.speed}Mbps"} for n, s in if_stats.items() if s.isup]
        st.dataframe(pd.DataFrame(if_data), use_container_width=True)

    # 5. Top Consumers
    with proc_placeholder.container():
        st.subheader("👁️ TOP CONSUMERS")
        procs = []
        for p in psutil.process_iter(['name', 'cpu_percent', 'memory_percent']):
            try: procs.append(p.info)
            except: pass
        top_df = pd.DataFrame(procs).sort_values(by='cpu_percent', ascending=False).head(5)
        st.dataframe(top_df, use_container_width=True)

    # 7. Disk Throughput
    with io_placeholder.container():
        st.subheader("⚡ DISK THROUGHPUT")
        read_speed = (disk_io.read_bytes - st.session_state.last_io.read_bytes) / time_delta
        write_speed = (disk_io.write_bytes - st.session_state.last_io.write_bytes) / time_delta
        
        st.metric("READ SPEED", f"{get_size(read_speed)}/s")
        st.metric("WRITE SPEED", f"{get_size(write_speed)}/s")
        
        st.session_state.last_io = disk_io
        st.session_state.last_time = now

    # 8. Active Sockets
    with socket_placeholder.container():
        st.subheader("🔌 ACTIVE SOCKETS")
        try:
            connections = psutil.net_connections(kind='inet')
            conn_data = []
            for c in connections[:10]:
                laddr = f"{c.laddr.ip}:{c.laddr.port}"
                raddr = f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else "LISTENING"
                conn_data.append({"Local Address": laddr, "Remote Address": raddr, "Status": c.status})
            st.table(pd.DataFrame(conn_data))
        except Exception:
            st.info("Run as Administrator to see detailed socket information.")

    time.sleep(refresh_rate)
