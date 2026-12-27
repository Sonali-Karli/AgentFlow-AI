"""
styles.py
Custom CSS for the AgentFlow AI dark / glassmorphism theme.
Injected once via st.markdown(..., unsafe_allow_html=True).
"""

CUSTOM_CSS = """
<style>
:root{
  --bg-0:#0a0e17;
  --bg-1:#0f1523;
  --panel:rgba(255,255,255,0.045);
  --panel-border:rgba(255,255,255,0.09);
  --orange:#ff8a3d;
  --orange-soft:rgba(255,138,61,0.15);
  --blue:#3d9bff;
  --blue-soft:rgba(61,155,255,0.15);
  --text-hi:#eef2f8;
  --text-mid:#a9b4c4;
  --text-low:#6b7789;
  --good:#3ddc97;
  --warn:#ffc857;
  --bad:#ff5c6c;
}

.stApp{
  background:
    radial-gradient(1200px 600px at 10% -10%, rgba(61,155,255,0.10), transparent 60%),
    radial-gradient(1000px 600px at 100% 0%, rgba(255,138,61,0.08), transparent 55%),
    var(--bg-0);
  color: var(--text-hi);
}

section[data-testid="stSidebar"]{
  background: linear-gradient(180deg, var(--bg-1), var(--bg-0));
  border-right: 1px solid var(--panel-border);
}

h1,h2,h3,h4{ color: var(--text-hi) !important; font-family: 'Segoe UI', system-ui, sans-serif; letter-spacing:-0.01em;}
p, span, label, div { color: var(--text-mid); }

/* Glass card */
.glass-card{
  background: var(--panel);
  border: 1px solid var(--panel-border);
  border-radius: 16px;
  padding: 20px 22px;
  backdrop-filter: blur(14px);
  box-shadow: 0 8px 30px rgba(0,0,0,0.25);
  margin-bottom: 14px;
}

.metric-card{
  background: var(--panel);
  border: 1px solid var(--panel-border);
  border-radius: 14px;
  padding: 16px 18px;
  backdrop-filter: blur(10px);
  text-align:left;
}
.metric-card .metric-label{ font-size:0.78rem; color:var(--text-low); text-transform:uppercase; letter-spacing:0.06em; }
.metric-card .metric-value{ font-size:1.9rem; font-weight:700; color:var(--text-hi); margin-top:2px;}
.metric-card .metric-accent{ height:3px; width:38px; border-radius:2px; margin-top:10px; background:linear-gradient(90deg,var(--orange),var(--blue)); }

.badge{
  display:inline-block; padding:3px 11px; border-radius:999px;
  font-size:0.72rem; font-weight:600; letter-spacing:0.02em;
}
.badge-online{ background: rgba(61,220,151,0.14); color: var(--good); border:1px solid rgba(61,220,151,0.3);}
.badge-demo{ background: rgba(255,200,87,0.14); color: var(--warn); border:1px solid rgba(255,200,87,0.3);}
.badge-idle{ background: rgba(255,255,255,0.06); color: var(--text-low); border:1px solid var(--panel-border);}
.badge-orange{ background: var(--orange-soft); color: var(--orange); border:1px solid rgba(255,138,61,0.35);}
.badge-blue{ background: var(--blue-soft); color: var(--blue); border:1px solid rgba(61,155,255,0.35);}

.agent-card{
  background: var(--panel);
  border: 1px solid var(--panel-border);
  border-left: 3px solid var(--orange);
  border-radius: 12px;
  padding: 16px 18px;
  margin-bottom: 12px;
}
.agent-card h4{ margin:0 0 4px 0; }
.agent-card .agent-desc{ font-size:0.86rem; color:var(--text-mid); margin-bottom:8px; }
.agent-card .agent-caps{ font-size:0.78rem; color:var(--text-low); }

.timeline-item{
  display:flex; align-items:flex-start; gap:10px;
  padding:7px 0; font-size:0.9rem;
}
.timeline-dot-done{ color: var(--good); }
.timeline-dot-active{ color: var(--orange); }
.timeline-dot-pending{ color: var(--text-low); }

.app-title{
  font-size:1.35rem; font-weight:800;
  background: linear-gradient(90deg, var(--orange), var(--blue));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  margin-bottom:0;
}
.app-subtitle{ font-size:0.78rem; color:var(--text-low); margin-top:-4px; }

.hr-soft{ border:none; border-top:1px solid var(--panel-border); margin:14px 0; }

.section-header{
  font-size:1.05rem; font-weight:700; color:var(--text-hi);
  margin: 6px 0 10px 0; display:flex; align-items:center; gap:8px;
}

.stButton>button{
  background: linear-gradient(90deg, rgba(255,138,61,0.16), rgba(61,155,255,0.16));
  border: 1px solid var(--panel-border);
  color: var(--text-hi);
  border-radius: 10px;
  font-weight:600;
}
.stButton>button:hover{ border-color: var(--orange); color: var(--orange); }

.chat-bubble-user{
  background: var(--blue-soft); border:1px solid rgba(61,155,255,0.3);
  border-radius: 14px 14px 4px 14px; padding:12px 16px; margin:8px 0; color:var(--text-hi);
}
.chat-bubble-agent{
  background: var(--panel); border:1px solid var(--panel-border);
  border-radius: 14px 14px 14px 4px; padding:12px 16px; margin:8px 0; color:var(--text-hi);
}

code, pre { background: #0d1420 !important; }
</style>
"""


def inject_css() -> None:
    import streamlit as st

    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
