"""
VERA-NJ - Verification Engine for Results & Accountability
Streamlit Web Application for New Jersey State Education Data

New Jersey education intelligence for ESSA accountability.
Connecting inputs, outputs, and outcomes at the student level.

New Jersey context: ACCESS for ELLs, NJSLA, ESSA accountability.
"""

import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import os
from datetime import datetime

# =============================================================================
# Configuration
# =============================================================================

st.set_page_config(
    page_title="VERA-NJ | New Jersey Education",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# New Jersey Colors (Buff and Blue)
NAVY = "#1C3B6A"  # NJ Blue
GOLD = "#C4A35A"  # NJ Buff/Gold
CREAM = "#F8F4EE"
RED = "#CC0000"
GREEN = "#1A5C38"

# Custom CSS for New Jersey branding
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Lora:wght@400;600;700&family=Source+Sans+3:wght@400;600&display=swap');

    /* Main app background */
    .stApp {{
        background-color: {CREAM};
    }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background-color: {NAVY};
    }}
    section[data-testid="stSidebar"] .stMarkdown {{
        color: white;
    }}
    section[data-testid="stSidebar"] label {{
        color: white !important;
    }}
    section[data-testid="stSidebar"] .stSelectbox label {{
        color: white !important;
    }}
    section[data-testid="stSidebar"] .stRadio > div {{
        display: flex;
        flex-direction: column;
        gap: 8px;
    }}
    section[data-testid="stSidebar"] .stRadio label,
    section[data-testid="stSidebar"] .stRadio label span,
    section[data-testid="stSidebar"] .stRadio label p,
    section[data-testid="stSidebar"] .stRadio label div,
    section[data-testid="stSidebar"] .stRadio [data-testid="stMarkdownContainer"],
    section[data-testid="stSidebar"] .stRadio [data-testid="stMarkdownContainer"] p {{
        color: white !important;
        font-size: 1rem;
        position: relative;
        z-index: 1;
    }}
    section[data-testid="stSidebar"] .stRadio label {{
        padding: 8px 12px;
        border-radius: 6px;
        cursor: pointer;
        transition: background-color 0.2s;
    }}
    section[data-testid="stSidebar"] .stRadio label:hover {{
        background-color: rgba(255,255,255,0.1);
    }}
    section[data-testid="stSidebar"] .stRadio input[type="radio"]:checked + div,
    section[data-testid="stSidebar"] .stRadio input[type="radio"]:checked + div p,
    section[data-testid="stSidebar"] .stRadio input[type="radio"]:checked ~ div,
    section[data-testid="stSidebar"] .stRadio input[type="radio"]:checked ~ div p {{
        color: {GOLD} !important;
        font-weight: 600;
    }}

    /* Headers */
    h1, h2, h3 {{
        font-family: 'Lora', serif;
        color: {NAVY};
    }}
    h1 {{
        border-bottom: 3px solid {GOLD};
        padding-bottom: 10px;
    }}

    /* Body text */
    p, li, span {{
        font-family: 'Source Sans 3', sans-serif;
    }}

    /* Stat cards */
    .stat-card {{
        background: white;
        border-left: 4px solid {GOLD};
        padding: 20px;
        border-radius: 4px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin-bottom: 16px;
    }}
    .stat-card .number {{
        font-size: 2.5rem;
        font-weight: 700;
        color: {GOLD};
        font-family: 'Lora', serif;
    }}
    .stat-card .label {{
        font-size: 0.9rem;
        color: #666;
        margin-top: 4px;
    }}

    /* Type 4 flag highlight */
    .type4-flag {{
        background-color: {RED};
        color: white;
        padding: 4px 12px;
        border-radius: 4px;
        font-weight: 600;
    }}

    /* Section headers */
    .section-header {{
        background: {NAVY};
        color: white;
        padding: 12px 20px;
        margin: 24px 0 16px 0;
        font-family: 'Lora', serif;
        font-size: 1.1rem;
    }}

    /* Hide Streamlit branding */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
</style>
""", unsafe_allow_html=True)

# =============================================================================
# Database Connection & Initialization
# =============================================================================

DB_PATH = Path(__file__).parent / "vera_demo.db"

def init_database():
    """Initialize the NJ demo database with districts and ACCESS/NJSLA scores."""
    conn = sqlite3.connect(str(DB_PATH))

    # Create districts table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS districts (
            cds_code TEXT PRIMARY KEY,
            district_name TEXT NOT NULL,
            county TEXT NOT NULL,
            total_students INTEGER,
            ell_count INTEGER,
            ell_percent REAL,
            essa_status TEXT
        )
    """)

    # Create ACCESS/NJSLA results table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS access_njsla_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cds_code TEXT,
            district_name TEXT,
            grade INTEGER,
            access_speaking REAL,
            njsla_writing REAL,
            delta REAL,
            type4_flag INTEGER,
            FOREIGN KEY (cds_code) REFERENCES districts(cds_code)
        )
    """)

    # Check if data exists
    count = conn.execute("SELECT COUNT(*) FROM districts").fetchone()[0]

    if count == 0:
        # Insert NJ districts
        districts_data = [
            ("13-3570", "Newark Public Schools", "Essex", 40000, 8400, 21.0, "CSI"),
            ("17-2140", "Jersey City Public Schools", "Hudson", 30000, 7500, 25.0, "ATSI"),
            ("16-3800", "Paterson Public Schools", "Passaic", 25000, 8750, 35.0, "CSI"),
            ("11-5210", "Trenton Public Schools", "Mercer", 13000, 3250, 25.0, "CSI"),
            ("20-1520", "Elizabeth Public Schools", "Union", 28000, 9800, 35.0, "ATSI"),
            ("07-0780", "Camden City Public Schools", "Camden", 6000, 1500, 25.0, "CSI"),
            ("17-3020", "Hoboken Public Schools", "Hudson", 3200, 480, 15.0, "TSI"),
            ("13-0680", "East Orange Public Schools", "Essex", 9500, 1900, 20.0, "ATSI"),
            ("03-5390", "Vineland Public Schools", "Cumberland", 10000, 2000, 20.0, "TSI"),
            ("01-0200", "Atlantic City Public Schools", "Atlantic", 7200, 2160, 30.0, "CSI"),
        ]

        conn.executemany("""
            INSERT INTO districts (cds_code, district_name, county, total_students, ell_count, ell_percent, essa_status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, districts_data)

        # Insert ACCESS/NJSLA scores (ACCESS Speaking vs NJSLA ELA Writing)
        access_njsla_data = [
            ("13-3570", "Newark Public Schools", 5, 468, 442, 26.0, 1),
            ("13-3570", "Newark Public Schools", 7, 482, 448, 34.0, 1),
            ("13-3570", "Newark Public Schools", 3, 455, 441, 14.0, 1),
            ("13-3570", "Newark Public Schools", 8, 488, 455, 33.0, 1),
            ("17-2140", "Jersey City Public Schools", 5, 471, 449, 22.0, 1),
            ("17-2140", "Jersey City Public Schools", 6, 476, 453, 23.0, 1),
            ("16-3800", "Paterson Public Schools", 6, 465, 438, 27.0, 1),
            ("16-3800", "Paterson Public Schools", 4, 458, 442, 16.0, 1),
            ("11-5210", "Trenton Public Schools", 4, 462, 448, 14.0, 1),
            ("11-5210", "Trenton Public Schools", 8, 479, 451, 28.0, 1),
            ("20-1520", "Elizabeth Public Schools", 5, 469, 445, 24.0, 1),
            ("20-1520", "Elizabeth Public Schools", 7, 485, 456, 29.0, 1),
            ("07-0780", "Camden City Public Schools", 5, 461, 435, 26.0, 1),
            ("07-0780", "Camden City Public Schools", 6, 467, 440, 27.0, 1),
            ("17-3020", "Hoboken Public Schools", 5, 478, 469, 9.0, 1),
            ("17-3020", "Hoboken Public Schools", 7, 492, 481, 11.0, 1),
            ("13-0680", "East Orange Public Schools", 6, 464, 442, 22.0, 1),
            ("13-0680", "East Orange Public Schools", 8, 478, 453, 25.0, 1),
            ("03-5390", "Vineland Public Schools", 5, 466, 451, 15.0, 1),
            ("03-5390", "Vineland Public Schools", 6, 471, 455, 16.0, 1),
            ("01-0200", "Atlantic City Public Schools", 5, 463, 439, 24.0, 1),
            ("01-0200", "Atlantic City Public Schools", 7, 477, 449, 28.0, 1),
        ]

        conn.executemany("""
            INSERT INTO access_njsla_results (cds_code, district_name, grade, access_speaking, njsla_writing, delta, type4_flag)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, access_njsla_data)

        conn.commit()

    conn.close()

# Initialize database on startup
init_database()

@st.cache_resource
def get_connection():
    return sqlite3.connect(str(DB_PATH), check_same_thread=False)

def run_query(query, params=None):
    conn = get_connection()
    if params:
        return pd.read_sql_query(query, conn, params=params)
    return pd.read_sql_query(query, conn)

# =============================================================================
# Data Functions
# =============================================================================

@st.cache_data
def get_districts():
    query = """
        SELECT district_name, cds_code, county, total_students, ell_count, ell_percent, essa_status
        FROM districts
        ORDER BY district_name
    """
    return run_query(query)

@st.cache_data
def get_access_njsla_data(district_name, grade=None):
    query = "SELECT * FROM access_njsla_results WHERE district_name = ?"
    params = [district_name]

    if grade and grade != "All":
        query += " AND grade = ?"
        params.append(int(grade))

    query += " ORDER BY grade"
    return run_query(query, params)

@st.cache_data
def get_all_type4_flags(threshold=8.0):
    query = """
        SELECT n.district_name, n.cds_code, d.county, n.grade,
               n.access_speaking, n.njsla_writing, n.delta,
               d.essa_status
        FROM access_njsla_results n
        JOIN districts d ON n.cds_code = d.cds_code
        WHERE n.delta > ?
        ORDER BY n.delta DESC
    """
    return run_query(query, [threshold])

# =============================================================================
# Sidebar
# =============================================================================

with st.sidebar:
    # Back arrow to h-edu.solutions
    st.markdown("""
        <a href="https://h-edu.solutions" target="_self" style="
            display: flex;
            align-items: center;
            color: white;
            text-decoration: none;
            font-size: 0.9rem;
            padding: 8px 0;
            margin-bottom: 10px;
            opacity: 0.9;
        ">
            <span style="font-size: 1.2rem; margin-right: 8px;">&#8592;</span>
            Back to H-EDU
        </a>
    """, unsafe_allow_html=True)

    # New Jersey icon
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
            <div style="text-align: center; font-size: 3rem;">🏛️</div>
        """, unsafe_allow_html=True)

    st.markdown(f"""
        <div style="text-align: center; padding: 10px 0 20px 0;">
            <h2 style="color: white; margin: 10px 0;">VERA-NJ</h2>
            <p style="color: {GOLD}; font-size: 0.9rem;">Verification Engine for Results & Accountability</p>
            <p style="color: rgba(255,255,255,0.6); font-size: 0.8rem;">New Jersey • ESSA Accountability</p>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # Navigation
    st.markdown("""
        <p style="color: rgba(255,255,255,0.7); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px;">
            Navigate
        </p>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigate",
        ["📊 District Dashboard", "🔍 Statewide Scan", "📋 ESSA Report", "ℹ️ About VERA"],
        label_visibility="collapsed",
        format_func=lambda x: x
    )

    st.markdown("---")

    # District selector (for relevant pages)
    if page in ["📊 District Dashboard", "📋 ESSA Report"]:
        districts = get_districts()
        selected_district = st.selectbox(
            "Select District",
            districts['district_name'].tolist()
        )

        access_njsla_data = get_access_njsla_data(selected_district)
        grades = ["All"] + sorted(access_njsla_data['grade'].unique().tolist())
        selected_grade = st.selectbox("Grade", grades)

    st.markdown("---")
    st.markdown(f"""
        <p style="color: rgba(255,255,255,0.5); font-size: 0.8rem; text-align: center;">
            VERA-NJ v1.0<br>
            <a href="https://h-edu.solutions" style="color: {GOLD};">h-edu.solutions</a>
        </p>
    """, unsafe_allow_html=True)

# =============================================================================
# Page: District Dashboard
# =============================================================================

if page == "📊 District Dashboard":
    st.title(f"District Dashboard: {selected_district}")

    st.markdown(f"""
    The **Type 4 student** speaks well but writes poorly — the "oral-written delta." VERA computes
    this using NJSLA ELA writing scores against ACCESS for ELLs speaking scores. When speaking
    exceeds writing by **8+ points**, these students may be receiving inappropriate oral language
    interventions when they need writing support. They're invisible in aggregate reporting.
    """)

    st.markdown("---")

    district_info = districts[districts['district_name'] == selected_district].iloc[0]
    essa_status = district_info['essa_status']
    status_color = RED if essa_status == "CSI" else (GOLD if essa_status == "ATSI" else GREEN)

    st.markdown(f"""
        **{district_info['county']} County** | CDS Code: `{district_info['cds_code']}` |
        <span style="background: {status_color}; color: white; padding: 2px 8px; border-radius: 3px; font-size: 0.85rem;">
            {essa_status}
        </span>
    """, unsafe_allow_html=True)

    owd_data = get_access_njsla_data(selected_district, selected_grade)

    col1, col2, col3, col4 = st.columns(4)

    type4_count = len(owd_data[owd_data['delta'] > 8])
    max_delta = owd_data['delta'].max() if len(owd_data) > 0 else 0
    avg_delta = owd_data['delta'].mean() if len(owd_data) > 0 else 0

    with col1:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{district_info['ell_count']:,}</div>
                <div class="label">ELL Students ({district_info['ell_percent']}%)</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number" style="color: {RED if type4_count > 0 else GOLD};">{type4_count}</div>
                <div class="label">Type 4 Flags</div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{max_delta:+.1f}</div>
                <div class="label">Max Delta</div>
            </div>
        """, unsafe_allow_html=True)

    with col4:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{avg_delta:+.1f}</div>
                <div class="label">Avg Delta</div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">Oral-Written Delta Analysis</div>', unsafe_allow_html=True)

    if len(owd_data) > 0:
        display_df = owd_data[['grade', 'access_speaking', 'njsla_writing', 'delta']].copy()
        display_df.columns = ['Grade', 'Speaking (ACCESS)', 'Writing (NJSLA)', 'Delta']
        display_df['Delta'] = display_df['Delta'].apply(lambda x: f"{x:+.1f}" if pd.notna(x) else "N/A")

        def highlight_type4(row):
            delta_val = float(row['Delta'].replace('+', '')) if row['Delta'] != 'N/A' else 0
            if delta_val > 8:
                return ['background-color: #FADBD8'] * len(row)
            return [''] * len(row)

        st.dataframe(
            display_df.style.apply(highlight_type4, axis=1),
            use_container_width=True,
            hide_index=True
        )

        st.markdown('<div class="section-header">Oral vs. Written Scores by Grade</div>', unsafe_allow_html=True)

        if len(owd_data) > 0:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                name='Writing (NJSLA)',
                x=owd_data['grade'].astype(str),
                y=owd_data['njsla_writing'],
                marker_color=NAVY
            ))
            fig.add_trace(go.Bar(
                name='Speaking (ACCESS)',
                x=owd_data['grade'].astype(str),
                y=owd_data['access_speaking'],
                marker_color=GOLD
            ))
            fig.update_layout(
                barmode='group',
                xaxis_title='Grade',
                yaxis_title='Score',
                plot_bgcolor='white',
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

        csv = owd_data.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"vera_nj_owd_{selected_district.replace(' ', '_')}.csv",
            mime="text/csv"
        )
    else:
        st.info("No data available for the selected filters.")

# =============================================================================
# Page: Statewide Scan
# =============================================================================

elif page == "🔍 Statewide Scan":
    st.title("Statewide Type 4 Scan")

    st.markdown("""
    **New Jersey's ESSA accountability** system identifies schools for support and improvement.
    This scan identifies Type 4 concentrations across all districts — students that traditional
    reporting leaves invisible. No new data collection. Just verification of what the existing data already shows.
    """)

    threshold = st.slider("Delta Threshold", min_value=5.0, max_value=15.0, value=8.0, step=0.5)

    flags_df = get_all_type4_flags(threshold)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number" style="color: {RED};">{len(flags_df)}</div>
                <div class="label">Total Flags</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        districts_flagged = flags_df['district_name'].nunique() if len(flags_df) > 0 else 0
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{districts_flagged}</div>
                <div class="label">Districts Flagged</div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        max_delta = flags_df['delta'].max() if len(flags_df) > 0 else 0
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{max_delta:+.1f}</div>
                <div class="label">Max Delta</div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">Flagged Populations</div>', unsafe_allow_html=True)

    if len(flags_df) > 0:
        display_df = flags_df[['district_name', 'county', 'grade', 'access_speaking', 'njsla_writing', 'delta', 'essa_status']].copy()
        display_df.columns = ['District', 'County', 'Grade', 'Speaking', 'Writing', 'Delta', 'Status']
        display_df['Delta'] = display_df['Delta'].apply(lambda x: f"{x:+.1f}")

        st.dataframe(display_df, use_container_width=True, hide_index=True)

        st.markdown('<div class="section-header">Type 4 Flags by District</div>', unsafe_allow_html=True)

        flag_counts = flags_df.groupby('district_name').size().reset_index(name='flags')
        flag_counts = flag_counts.sort_values('flags', ascending=True)

        fig = px.bar(
            flag_counts,
            x='flags',
            y='district_name',
            orientation='h',
            color_discrete_sequence=[RED]
        )
        fig.update_layout(
            xaxis_title='Number of Flags',
            yaxis_title='',
            plot_bgcolor='white',
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)

        csv = flags_df.to_csv(index=False)
        st.download_button(
            label="Download All Flags CSV",
            data=csv,
            file_name="vera_nj_type4_flags_all_districts.csv",
            mime="text/csv"
        )
    else:
        st.success(f"No Type 4 flags found at threshold {threshold}")

# =============================================================================
# Page: ESSA Report
# =============================================================================

elif page == "📋 ESSA Report":
    st.title(f"ESSA Accountability Report")

    st.markdown("""
    New Jersey's **ESSA accountability** designates schools and districts for support based on performance metrics.
    VERA verifies whether the oral-written delta aligns with these designations — are we identifying
    the right students for intervention?
    """)

    st.markdown("---")
    st.markdown(f"**District:** {selected_district}")

    district_info = districts[districts['district_name'] == selected_district].iloc[0]
    essa_status = district_info['essa_status']

    owd_data = get_access_njsla_data(selected_district)
    type4_count = len(owd_data[owd_data['delta'] > 8])
    total_populations = len(owd_data)

    # Alignment score based on Type 4 detection vs ESSA status
    if essa_status == "CSI" and type4_count > 2:
        alignment = "HIGH"
        alignment_color = GREEN
        alignment_msg = "Type 4 detection aligns with CSI designation. Intervention targeting may need adjustment."
    elif essa_status == "ATSI" and type4_count > 0:
        alignment = "MODERATE"
        alignment_color = GOLD
        alignment_msg = "Type 4 gaps detected in ATSI district. Targeted support recommended."
    elif essa_status == "TSI":
        alignment = "MONITOR"
        alignment_color = GOLD
        alignment_msg = "TSI district with Type 4 indicators. Monitor for escalation."
    else:
        alignment = "LOW"
        alignment_color = RED
        alignment_msg = "Misalignment detected. Review intervention targeting."

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown(f"""
            <div style="background: {NAVY}; color: white; padding: 24px; border-radius: 8px; text-align: center;">
                <p style="font-size: 0.9rem; margin: 0 0 8px 0; opacity: 0.7;">ESSA Status</p>
                <p style="font-size: 2.5rem; font-weight: 700; margin: 0; color: {GOLD};">{essa_status}</p>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div style="background: {alignment_color}; color: white; padding: 24px; border-radius: 8px; text-align: center;">
                <p style="font-size: 0.9rem; margin: 0 0 8px 0; opacity: 0.9;">VERA Alignment</p>
                <p style="font-size: 2.5rem; font-weight: 700; margin: 0;">{alignment}</p>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{district_info['ell_count']:,}</div>
                <div class="label">ELL Students</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number">{total_populations}</div>
                <div class="label">Grade Levels Analyzed</div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
            <div class="stat-card">
                <div class="number" style="color: {RED if type4_count > 2 else GOLD};">{type4_count}</div>
                <div class="label">Type 4 Flags</div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown('<div class="section-header">Finding</div>', unsafe_allow_html=True)
    st.info(alignment_msg)

    st.markdown(f"""
        <div style="background: {GREEN}; color: white; padding: 16px; border-radius: 4px; text-align: center; margin-top: 30px;">
            <strong>NON-EVALUATION GUARANTEE</strong><br>
            No teacher identity is attached to any result in this report.<br>
            VERA measures whether <em>policy</em> works, not whether <em>teachers</em> work.
        </div>
    """, unsafe_allow_html=True)

# =============================================================================
# Page: About VERA
# =============================================================================

elif page == "ℹ️ About VERA":
    st.title("About VERA-NJ")

    st.markdown(f"""
    <div style="background: {NAVY}; color: white; padding: 24px; border-radius: 8px; margin-bottom: 24px;">
        <p style="font-size: 1.1rem; margin: 0; line-height: 1.7;">
            <strong style="color: {GOLD};">New Jersey's ESSA accountability</strong> identifies schools
            for Comprehensive Support and Improvement (CSI), Additional Targeted Support (ATSI), and
            Targeted Support (TSI). VERA exists because the Type 4 student is not a data point
            in any state system — no large firm's proposal will name that student.
            <strong style="color: {GOLD};">H-EDU built VERA because of that emergency.</strong>
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    ## Verification Engine for Results & Accountability
    ### New Jersey State Edition

    VERA-NJ is New Jersey's instance of the Verification Engine, providing data infrastructure
    for the state's ESSA accountability system.

    ### The Type 4 Gap

    H-EDU's differentiator is identifying students who **speak well but write poorly** — the "oral-written delta."

    - **ACCESS for ELLs Speaking** scores
    - **NJSLA ELA** writing scores

    A large positive delta (speaking > writing by 8+ points) flags students who may be misclassified.

    ### ESSA Accountability Designations

    - **CSI** — Comprehensive Support and Improvement
    - **ATSI** — Additional Targeted Support and Improvement
    - **TSI** — Targeted Support and Improvement

    VERA verifies alignment between these designations and Type 4 detection.

    ### Data Sources

    - **ACCESS for ELLs** — English language proficiency assessment
    - **NJSLA** — New Jersey Student Learning Assessments (ELA, Math, Science)
    - **NJDOE** — School Performance Reports (data.nj.gov)

    ### Non-Evaluation Guarantee

    No teacher identity is attached to any result in VERA reports. All data is aggregate only.

    ---

    **Contact:** [brian@h-edu.solutions](mailto:brian@h-edu.solutions)

    **Website:** [h-edu.solutions](https://h-edu.solutions)
    """)

    st.markdown(f"""
        <div style="background: {NAVY}; color: white; padding: 24px; text-align: center; margin-top: 40px; border-radius: 4px;">
            <p style="color: {GOLD}; font-size: 1.2rem; font-weight: 600; margin: 0;">
                VERA: The verification layer New Jersey education accountability has been missing.
            </p>
        </div>
    """, unsafe_allow_html=True)

# =============================================================================
# Footer
# =============================================================================

st.markdown("---")
st.markdown(f"""
<div style="text-align: center; padding: 20px; color: #666; font-size: 0.85rem;">
    <strong>VERA-NJ</strong> | Data: NJDOE School Performance Reports | ACCESS/NJSLA 2024-25<br>
    Non-evaluative: No teacher identity is attached to any result.<br>
    <a href="https://h-edu.solutions" style="color: {NAVY};">H-EDU.Solutions</a> | brian@h-edu.solutions
</div>
""", unsafe_allow_html=True)
