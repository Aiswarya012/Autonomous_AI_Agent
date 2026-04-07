import httpx
import streamlit as st

API_BASE = "http://localhost:8000"

SAMPLE_LOGS = {
    "Select a sample log...": "",
    "Nginx Upstream Timeout": "ERROR [nginx] upstream timed out (110: Connection timed out) while connecting to upstream, client: 192.168.1.50, server: api.example.com",
    "Redis RDB Snapshot Failure": "ERROR [redis] MISCONF Redis is configured to save RDB snapshots, but it is currently not able to persist on disk",
    "OOM Killer": "CRITICAL [OOMKiller] Out of memory: Kill process 5678 (python3) score 880 or sacrifice child",
    "Elasticsearch Split Brain": "CRITICAL [elasticsearch] master not discovered yet: have discovered []; discovery will continue",
    "SSH Brute Force": "ERROR [sshd] Authentication failed for user root from 203.0.113.42 port 22 ssh2",
    "Kubernetes CrashLoop": "WARNING [kubernetes] Back-off restarting failed container app-server in pod app-server-7d4b8c6f5-x2k9m",
    "Docker Port Conflict": "ERROR [docker] driver failed programming external connectivity on endpoint: Bind for 0.0.0.0:80 failed: port is already allocated",
    "Kafka Partition Error": "ERROR [kafka] NotLeaderForPartitionException: This server is not the leader for topic-partition orders-0",
    "Celery Connection Refused": "ERROR [celery] Task app.tasks.process_payment[abc-123] raised unexpected: ConnectionRefusedError(111, 'Connection refused')",
    "Disk SMART Error": "WARNING [disk] /dev/sda1: SMART error: Current Pending Sector Count is non-zero",
}

st.set_page_config(
    page_title="AI Log Analyzer",
    page_icon="🔍",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("AI DevOps Log Analyzer")
st.caption("Offline analysis using Ollama + FAISS + LangGraph")


def check_health() -> bool:
    try:
        r = httpx.get(f"{API_BASE}/health", timeout=5)
        return r.status_code == 200
    except httpx.HTTPError:
        return False


def analyze_log(log_text: str) -> dict | None:
    try:
        r = httpx.post(
            f"{API_BASE}/api/v1/analyze",
            json={"log": log_text},
            timeout=120,
        )
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError as e:
        st.error(f"API Error: {e}")
        return None


with st.sidebar:
    st.header("System Status")
    healthy = check_health()
    if healthy:
        st.success("API: Online")
        st.success("LLM: Connected")
    else:
        st.error("API: Offline")
        st.info("Start the server:\n`uvicorn src.main:app --port 8000`")

    st.divider()
    st.header("Sample Logs")
    selected_sample = st.selectbox("Pick a sample:", list(SAMPLE_LOGS.keys()))

log_input = st.text_area(
    "Paste your log entry:",
    value=SAMPLE_LOGS.get(selected_sample, ""),
    height=120,
    placeholder="Paste an application or system log here...",
)

analyze_btn = st.button("Analyze Log", type="primary", use_container_width=True, disabled=not healthy)

if analyze_btn and log_input.strip():
    with st.spinner("Running analysis pipeline..."):
        result = analyze_log(log_input.strip())

    if result:
        st.divider()

        st.subheader("Root Cause")
        st.info(result.get("root_cause", "N/A"))

        st.subheader("Explanation")
        st.write(result.get("explanation", "N/A"))

        st.subheader("Possible Causes")
        causes = result.get("possible_causes", [])
        if causes:
            for cause in causes:
                st.markdown(f"- {cause}")
        else:
            st.write("No specific causes identified.")

        col_fix, col_action = st.columns(2)
        with col_fix:
            st.subheader("Suggested Fix")
            st.success(result.get("suggested_fix", "N/A"))
        with col_action:
            st.subheader("Recommended Action")
            st.warning(result.get("action", "N/A"))

        st.divider()
        with st.expander("Raw JSON Response"):
            st.json(result)

elif analyze_btn and not log_input.strip():
    st.warning("Please enter a log entry to analyze.")
