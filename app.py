import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import time
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="PEO Quote Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Custom CSS -- professional dark-theme polish
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Global */
    .block-container {padding-top: 1.5rem;}

    /* Header */
    .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        padding: 2rem 2.5rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(255,255,255,0.06);
    }
    .main-header h1 {
        color: #e2e8f0;
        font-size: 2.2rem;
        margin-bottom: 0.25rem;
        font-weight: 700;
        letter-spacing: -0.02em;
    }
    .main-header p {
        color: #94a3b8;
        font-size: 1.05rem;
        margin: 0;
    }

    /* Cards */
    .metric-card {
        background: rgba(30, 41, 59, 0.65);
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 10px;
        padding: 1.25rem 1.5rem;
        text-align: center;
    }
    .metric-card .label {color: #94a3b8; font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.05em;}
    .metric-card .value {color: #e2e8f0; font-size: 1.9rem; font-weight: 700; margin: 0.3rem 0;}
    .metric-card .delta-good {color: #34d399; font-size: 0.9rem;}
    .metric-card .delta-bad  {color: #f87171; font-size: 0.9rem;}

    /* Provider badge */
    .provider-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
        margin-right: 0.5rem;
    }
    .badge-adp       {background: #1e3a5f; color: #60a5fa;}
    .badge-paychex    {background: #1a3a2a; color: #34d399;}
    .badge-insperity  {background: #3b1f3b; color: #c084fc;}

    /* Savings callout */
    .savings-box {
        background: linear-gradient(135deg, #064e3b 0%, #065f46 100%);
        border: 1px solid #10b981;
        border-radius: 10px;
        padding: 1.5rem 2rem;
        text-align: center;
        margin: 1rem 0;
    }
    .savings-box .amount {color: #34d399; font-size: 2.6rem; font-weight: 800;}
    .savings-box .label  {color: #a7f3d0; font-size: 1rem;}

    /* Email row */
    .email-row {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 8px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
    }
    .email-row:hover {border-color: rgba(96, 165, 250, 0.3);}

    /* JSON block */
    .json-display {
        background: #0d1117;
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 8px;
        padding: 1rem;
        font-family: 'JetBrains Mono', 'Fira Code', monospace;
        font-size: 0.82rem;
        overflow-x: auto;
    }

    /* Tab styling tweaks */
    .stTabs [data-baseweb="tab-list"] {gap: 0.5rem;}
    .stTabs [data-baseweb="tab"] {
        padding: 0.6rem 1.2rem;
        font-weight: 600;
    }

    /* Hide default streamlit footer */
    footer {visibility: hidden;}

    /* Comparison table colors */
    .cell-green {color: #34d399 !important; font-weight: 600;}
    .cell-red   {color: #f87171 !important; font-weight: 600;}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Load sample data
# ---------------------------------------------------------------------------
DATA_DIR = Path(__file__).parent / "sample_data"


@st.cache_data
def load_quotes():
    with open(DATA_DIR / "quotes.json") as f:
        return json.load(f)["quotes"]


@st.cache_data
def load_emails():
    with open(DATA_DIR / "sample_email.json") as f:
        return json.load(f)["emails"]


quotes = load_quotes()
emails = load_emails()

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
PROVIDER_COLORS = {
    "ADP TotalSource": "#60a5fa",
    "Paychex PEO": "#34d399",
    "Insperity": "#c084fc",
}


def calc_annual_medical(q):
    """Total annual employer medical cost."""
    tiers = q["medical_plans"]["tiers"]
    dist = q["medical_plans"]["tier_distribution"]
    contrib = q["medical_plans"]["employer_contribution_pct"] / 100
    monthly = sum(tiers[t] * dist[t] for t in tiers) * contrib
    return monthly * 12


def calc_annual_dental(q):
    return q["dental"]["per_employee_monthly"] * q["employee_count"] * 12


def calc_annual_vision(q):
    return q["vision"]["per_employee_monthly"] * q["employee_count"] * 12


def calc_annual_admin(q):
    return q["admin_fee_per_employee_monthly"] * q["employee_count"] * 12


def calc_annual_wc(q):
    total = 0
    for cc in q["workers_comp"]["class_codes"]:
        total += (cc["rate_per_100"] / 100) * cc["payroll_estimate"]
    return total * q["workers_comp"]["experience_mod"]


def calc_annual_additional(q):
    svc = q["additional_services"]
    ee = q["employee_count"]
    monthly = (svc["401k_admin_per_employee_monthly"] + svc["eap_per_employee_monthly"]) * ee + svc["cobra_admin_monthly"]
    return monthly * 12


def calc_total(q):
    return (
        calc_annual_medical(q)
        + calc_annual_dental(q)
        + calc_annual_vision(q)
        + calc_annual_admin(q)
        + calc_annual_wc(q)
        + calc_annual_additional(q)
    )


def fmt(val):
    return f"${val:,.0f}"


def fmt_monthly(val):
    return f"${val:,.2f}"


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown("""
<div class="main-header">
    <h1>PEO Quote Analyzer</h1>
    <p>AI-Powered Quote Extraction &amp; Comparison Engine</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_upload, tab_compare, tab_analysis, tab_email, tab_report = st.tabs([
    "Quote Upload",
    "Quote Comparison",
    "Cost Analysis",
    "Email Parser",
    "Report Generator",
])

# ===========================  TAB 1: Quote Upload  =========================
with tab_upload:
    st.markdown("### Upload PEO Quote PDF")
    st.markdown("Upload a PDF quote from any PEO provider. The AI engine extracts structured data automatically.")

    col_up, col_or, col_sample = st.columns([3, 1, 2])
    with col_up:
        uploaded = st.file_uploader("Drop a PEO quote PDF", type=["pdf"], label_visibility="collapsed")
    with col_or:
        st.markdown("<br><p style='text-align:center;color:#64748b;'>-- or --</p>", unsafe_allow_html=True)
    with col_sample:
        st.markdown("<br>", unsafe_allow_html=True)
        use_sample = st.button("Use Sample Quote (ADP TotalSource)", use_container_width=True)

    if uploaded or use_sample:
        source_label = uploaded.name if uploaded else "ADP_TotalSource_Quote_MeridianTech_2026Q2.pdf"
        st.markdown(f"**Processing:** `{source_label}`")

        # Simulated Claude extraction
        progress = st.progress(0, text="Initializing Claude API...")
        stages = [
            (15, "Parsing PDF structure..."),
            (30, "Extracting medical plan tiers..."),
            (45, "Reading admin fee schedule..."),
            (60, "Identifying workers comp class codes..."),
            (75, "Parsing tax rates and employer contributions..."),
            (90, "Validating extracted fields..."),
            (100, "Extraction complete"),
        ]
        for pct, msg in stages:
            time.sleep(0.35)
            progress.progress(pct, text=msg)

        st.success("Claude extracted 38 structured fields from the quote PDF.")

        sample = quotes[0]  # ADP

        col_left, col_right = st.columns(2)

        with col_left:
            st.markdown("#### Extracted Quote Summary")
            st.markdown(f"""
| Field | Value |
|-------|-------|
| **Provider** | {sample['provider']} |
| **Quote ID** | {sample['quote_id']} |
| **Effective Date** | {sample['effective_date']} |
| **Employee Count** | {sample['employee_count']} |
| **Medical Plan** | {sample['medical_plans']['plan_name']} |
| **Carrier** | {sample['medical_plans']['carrier']} |
| **Admin Fee** | {fmt_monthly(sample['admin_fee_per_employee_monthly'])}/ee/mo |
| **Experience Mod** | {sample['workers_comp']['experience_mod']} |
| **State** | {sample['taxes']['state']} |
""")

        with col_right:
            st.markdown("#### Raw Extracted JSON")
            extraction_payload = {
                "provider": sample["provider"],
                "quote_id": sample["quote_id"],
                "effective_date": sample["effective_date"],
                "employee_count": sample["employee_count"],
                "medical": {
                    "plan": sample["medical_plans"]["plan_name"],
                    "carrier": sample["medical_plans"]["carrier"],
                    "ee_only": sample["medical_plans"]["tiers"]["employee_only"],
                    "ee_spouse": sample["medical_plans"]["tiers"]["employee_spouse"],
                    "ee_children": sample["medical_plans"]["tiers"]["employee_children"],
                    "family": sample["medical_plans"]["tiers"]["family"],
                    "employer_contribution": f"{sample['medical_plans']['employer_contribution_pct']}%",
                },
                "dental_per_ee": sample["dental"]["per_employee_monthly"],
                "vision_per_ee": sample["vision"]["per_employee_monthly"],
                "admin_fee_per_ee": sample["admin_fee_per_employee_monthly"],
                "workers_comp_classes": len(sample["workers_comp"]["class_codes"]),
                "experience_mod": sample["workers_comp"]["experience_mod"],
            }
            st.json(extraction_payload)

        st.divider()
        st.markdown("#### Medical Plan Tier Rates")
        tier_df = pd.DataFrame({
            "Tier": ["Employee Only", "Employee + Spouse", "Employee + Children", "Family"],
            "Monthly Premium": [
                sample["medical_plans"]["tiers"]["employee_only"],
                sample["medical_plans"]["tiers"]["employee_spouse"],
                sample["medical_plans"]["tiers"]["employee_children"],
                sample["medical_plans"]["tiers"]["family"],
            ],
            "Enrolled": [
                sample["medical_plans"]["tier_distribution"]["employee_only"],
                sample["medical_plans"]["tier_distribution"]["employee_spouse"],
                sample["medical_plans"]["tier_distribution"]["employee_children"],
                sample["medical_plans"]["tier_distribution"]["family"],
            ],
        })
        tier_df["Employer Share (75%)"] = tier_df["Monthly Premium"] * 0.75
        tier_df["Monthly Premium"] = tier_df["Monthly Premium"].apply(lambda x: f"${x:,.2f}")
        tier_df["Employer Share (75%)"] = tier_df["Employer Share (75%)"].apply(lambda x: f"${x:,.2f}")
        st.dataframe(tier_df, use_container_width=True, hide_index=True)

        st.markdown("#### Workers Compensation Class Codes")
        wc_rows = []
        for cc in sample["workers_comp"]["class_codes"]:
            annual_premium = (cc["rate_per_100"] / 100) * cc["payroll_estimate"] * sample["workers_comp"]["experience_mod"]
            wc_rows.append({
                "Class Code": cc["code"],
                "Description": cc["description"],
                "Rate / $100": f"${cc['rate_per_100']:.2f}",
                "Est. Payroll": f"${cc['payroll_estimate']:,.0f}",
                "Annual Premium": f"${annual_premium:,.0f}",
            })
        st.dataframe(pd.DataFrame(wc_rows), use_container_width=True, hide_index=True)

# ========================  TAB 2: Quote Comparison  ========================
with tab_compare:
    st.markdown("### Side-by-Side PEO Quote Comparison")
    st.markdown("Comparing quotes for **Meridian Tech Solutions** -- 47 employees, Texas")

    # Top-level metrics
    totals = {q["provider"]: calc_total(q) for q in quotes}
    lowest_provider = min(totals, key=totals.get)
    highest_provider = max(totals, key=totals.get)
    savings = totals[highest_provider] - totals[lowest_provider]

    st.markdown(f"""
<div class="savings-box">
    <div class="label">Maximum Potential Annual Savings (vs. highest quote)</div>
    <div class="amount">{fmt(savings)}</div>
    <div class="label" style="margin-top:0.3rem;">{lowest_provider} vs. {highest_provider}</div>
</div>
""", unsafe_allow_html=True)

    # Cost category comparison table
    categories = [
        ("Medical (Employer Share)", calc_annual_medical),
        ("Dental", calc_annual_dental),
        ("Vision", calc_annual_vision),
        ("Admin Fees", calc_annual_admin),
        ("Workers Comp", calc_annual_wc),
        ("Additional Services", calc_annual_additional),
    ]

    comparison_data = {"Cost Category": [c[0] for c in categories] + ["TOTAL ANNUAL COST"]}
    for q in quotes:
        vals = [fn(q) for _, fn in categories]
        vals.append(sum(vals))
        comparison_data[q["provider"]] = vals

    comp_df = pd.DataFrame(comparison_data)

    # Determine lowest per row for highlighting
    provider_cols = [q["provider"] for q in quotes]

    def style_comparison(df):
        styles = pd.DataFrame("", index=df.index, columns=df.columns)
        for idx in df.index:
            row_vals = {c: df.at[idx, c] for c in provider_cols}
            min_val = min(row_vals.values())
            max_val = max(row_vals.values())
            for c in provider_cols:
                if df.at[idx, c] == min_val:
                    styles.at[idx, c] = "color: #34d399; font-weight: 700"
                elif df.at[idx, c] == max_val:
                    styles.at[idx, c] = "color: #f87171; font-weight: 700"
        # Bold total row
        last_idx = df.index[-1]
        styles.loc[last_idx] = styles.loc[last_idx].apply(lambda x: x + "; font-size: 1.05em; border-top: 2px solid #475569" if x else "font-size: 1.05em; font-weight:700; border-top: 2px solid #475569")
        return styles

    display_df = comp_df.copy()
    for c in provider_cols:
        display_df[c] = display_df[c].apply(lambda x: f"${x:,.0f}")

    st.dataframe(
        comp_df.style
        .apply(style_comparison, axis=None)
        .format({c: "${:,.0f}" for c in provider_cols}),
        use_container_width=True,
        hide_index=True,
        height=320,
    )

    st.markdown("<p style='font-size:0.8rem;color:#64748b;'>Green = lowest cost in category | Red = highest cost in category</p>", unsafe_allow_html=True)

    # Bar chart -- total annual cost
    st.markdown("#### Total Annual Cost by Provider")
    bar_df = pd.DataFrame({
        "Provider": provider_cols,
        "Total Annual Cost": [calc_total(q) for q in quotes],
    })
    fig_bar = px.bar(
        bar_df,
        x="Provider",
        y="Total Annual Cost",
        color="Provider",
        color_discrete_map=PROVIDER_COLORS,
        text_auto="$.3s",
    )
    fig_bar.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#e2e8f0",
        showlegend=False,
        yaxis_title="Annual Cost ($)",
        xaxis_title="",
        height=400,
    )
    fig_bar.update_traces(textposition="outside")
    st.plotly_chart(fig_bar, use_container_width=True)

    # Detailed per-employee monthly breakdown
    st.markdown("#### Per-Employee Monthly Cost Breakdown")
    ee_data = {"Cost Item": ["Medical (avg)", "Dental", "Vision", "Admin Fee", "WC (allocated)", "401(k) Admin", "EAP"]}
    for q in quotes:
        ee = q["employee_count"]
        avg_med = calc_annual_medical(q) / 12 / ee
        wc_mo = calc_annual_wc(q) / 12 / ee
        ee_data[q["provider"]] = [
            avg_med,
            q["dental"]["per_employee_monthly"],
            q["vision"]["per_employee_monthly"],
            q["admin_fee_per_employee_monthly"],
            wc_mo,
            q["additional_services"]["401k_admin_per_employee_monthly"],
            q["additional_services"]["eap_per_employee_monthly"],
        ]
    ee_df = pd.DataFrame(ee_data)
    st.dataframe(
        ee_df.style.format({c: "${:,.2f}" for c in provider_cols}),
        use_container_width=True,
        hide_index=True,
    )

# ========================  TAB 3: Cost Analysis  ===========================
with tab_analysis:
    st.markdown("### Detailed Cost Analysis")

    # Provider selector
    selected_provider = st.selectbox(
        "Select provider for detailed breakdown",
        provider_cols,
        index=1,  # default to Paychex (lowest)
    )
    sq = next(q for q in quotes if q["provider"] == selected_provider)

    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    with col_m1:
        st.metric("Total Annual", fmt(calc_total(sq)))
    with col_m2:
        st.metric("Monthly (all EEs)", fmt(calc_total(sq) / 12))
    with col_m3:
        st.metric("Per Employee/Month", fmt(calc_total(sq) / 12 / sq["employee_count"]))
    with col_m4:
        # Savings vs highest
        diff = calc_total(quotes[2]) - calc_total(sq)  # vs Insperity
        if diff > 0:
            st.metric("Savings vs. Highest", fmt(diff), delta=f"{diff/calc_total(quotes[2])*100:.1f}% lower", delta_color="normal")
        else:
            st.metric("Above Lowest", fmt(abs(diff)))

    st.divider()

    col_pie, col_detail = st.columns([1, 1])

    with col_pie:
        st.markdown("#### Cost Allocation")
        alloc = {
            "Medical": calc_annual_medical(sq),
            "Dental": calc_annual_dental(sq),
            "Vision": calc_annual_vision(sq),
            "Admin Fees": calc_annual_admin(sq),
            "Workers Comp": calc_annual_wc(sq),
            "Additional Services": calc_annual_additional(sq),
        }
        pie_df = pd.DataFrame({"Category": list(alloc.keys()), "Amount": list(alloc.values())})
        fig_pie = px.pie(
            pie_df,
            names="Category",
            values="Amount",
            color_discrete_sequence=["#60a5fa", "#34d399", "#c084fc", "#f59e0b", "#f87171", "#94a3b8"],
            hole=0.45,
        )
        fig_pie.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0",
            height=380,
            margin=dict(t=20, b=20),
            legend=dict(font=dict(size=11)),
        )
        fig_pie.update_traces(
            textinfo="percent+label",
            textfont_size=11,
            hovertemplate="%{label}: $%{value:,.0f}<extra></extra>",
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_detail:
        st.markdown("#### Breakdown Detail")
        for cat, amount in alloc.items():
            pct = amount / calc_total(sq) * 100
            st.markdown(f"**{cat}**")
            st.progress(pct / 100, text=f"{fmt(amount)} ({pct:.1f}%)")

    st.divider()

    # 12-month trend projection
    st.markdown("#### 12-Month Cost Projection")
    st.markdown("Projected with 0.4% monthly inflation on medical premiums, flat admin/WC.")

    months = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]
    trend_data = []
    for q in quotes:
        base = calc_total(q) / 12
        medical_base = calc_annual_medical(q) / 12
        non_medical = base - medical_base
        for i, m in enumerate(months):
            inflated_medical = medical_base * (1.004 ** i)
            trend_data.append({
                "Month": m,
                "Provider": q["provider"],
                "Monthly Cost": non_medical + inflated_medical,
            })
    trend_df = pd.DataFrame(trend_data)
    fig_trend = px.line(
        trend_df,
        x="Month",
        y="Monthly Cost",
        color="Provider",
        color_discrete_map=PROVIDER_COLORS,
        markers=True,
    )
    fig_trend.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#e2e8f0",
        height=380,
        yaxis_title="Monthly Cost ($)",
        xaxis_title="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    # Workers comp breakdown across providers
    st.divider()
    st.markdown("#### Workers Comp Rate Comparison by Class Code")
    wc_compare = []
    for q in quotes:
        for cc in q["workers_comp"]["class_codes"]:
            wc_compare.append({
                "Provider": q["provider"],
                "Class Code": f"{cc['code']} - {cc['description']}",
                "Rate per $100": cc["rate_per_100"],
            })
    wc_df = pd.DataFrame(wc_compare)
    fig_wc = px.bar(
        wc_df,
        x="Class Code",
        y="Rate per $100",
        color="Provider",
        color_discrete_map=PROVIDER_COLORS,
        barmode="group",
        text_auto=".2f",
    )
    fig_wc.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#e2e8f0",
        height=380,
        yaxis_title="Rate per $100 Payroll",
        xaxis_title="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig_wc, use_container_width=True)

# ========================  TAB 4: Email Parser  ============================
with tab_email:
    st.markdown("### Email Quote Inbox")
    st.markdown("Incoming quote emails are monitored and parsed automatically via Claude API.")

    # Summary metrics
    parsed_count = sum(1 for e in emails if e["parsed"])
    pending_count = len(emails) - parsed_count
    col_e1, col_e2, col_e3 = st.columns(3)
    with col_e1:
        st.metric("Total Emails", len(emails))
    with col_e2:
        st.metric("Quotes Extracted", parsed_count)
    with col_e3:
        st.metric("Pending Extraction", pending_count)

    st.divider()

    for email in emails:
        status_icon = "Parsed" if email["parsed"] else "Pending"
        status_color = "#34d399" if email["parsed"] else "#f59e0b"
        att = email["attachments"][0]

        with st.container():
            col_info, col_action = st.columns([4, 1])
            with col_info:
                st.markdown(f"""
<div class="email-row">
    <div style="display:flex; justify-content:space-between; align-items:center;">
        <div>
            <strong style="color:#e2e8f0;">{email['subject']}</strong><br>
            <span style="color:#94a3b8; font-size:0.85rem;">From: {email['from']} | {email['date'][:10]}</span>
        </div>
        <span style="color:{status_color}; font-weight:600; font-size:0.85rem; padding:0.2rem 0.6rem; border:1px solid {status_color}; border-radius:4px;">{status_icon}</span>
    </div>
    <div style="margin-top:0.5rem; color:#cbd5e1; font-size:0.9rem;">{email['body'][:180]}...</div>
    <div style="margin-top:0.5rem;">
        <span style="color:#94a3b8; font-size:0.8rem;">Attachment: {att['filename']} ({att['size_kb']} KB)</span>
    </div>
</div>
""", unsafe_allow_html=True)
            with col_action:
                st.markdown("<br>", unsafe_allow_html=True)
                if not email["parsed"]:
                    btn_key = f"extract_{email['id']}"
                    if st.button("Extract Quote", key=btn_key, use_container_width=True):
                        with st.spinner("Claude is parsing the attachment..."):
                            time.sleep(2.0)
                        st.success(f"Extracted quote from {att['filename']}")
                        st.json({
                            "provider_detected": email["from"].split("@")[1].split(".")[0].title(),
                            "fields_extracted": 34,
                            "confidence": 0.96,
                            "status": "ready_for_comparison",
                        })
                else:
                    st.markdown(f"<p style='text-align:center;color:#94a3b8;font-size:0.85rem;'><br>Provider: <strong>{email['provider_detected']}</strong><br>Quote: {email['quote_id_extracted']}</p>", unsafe_allow_html=True)

    st.divider()
    st.markdown("#### How It Works")
    col_h1, col_h2, col_h3, col_h4 = st.columns(4)
    with col_h1:
        st.markdown("**1. Email Arrives**")
        st.markdown("Gmail API monitors the quotes inbox for new messages with PDF attachments.")
    with col_h2:
        st.markdown("**2. PDF Extraction**")
        st.markdown("Claude API parses the PDF, identifying tables, rates, and plan structures.")
    with col_h3:
        st.markdown("**3. Data Validation**")
        st.markdown("Extracted fields are validated against known PEO quote schemas and flagged if incomplete.")
    with col_h4:
        st.markdown("**4. Ready to Compare**")
        st.markdown("Structured data flows directly into the comparison engine for instant analysis.")

# ========================  TAB 5: Report Generator  ========================
with tab_report:
    st.markdown("### Generate Comparison Report")
    st.markdown("Export a professional comparison report for your client.")

    col_cfg, col_preview = st.columns([1, 2])

    with col_cfg:
        st.markdown("#### Report Configuration")
        client_name = st.text_input("Client Name", value="Meridian Tech Solutions")
        report_providers = st.multiselect(
            "Include Providers",
            provider_cols,
            default=provider_cols,
        )
        include_sections = st.multiselect(
            "Sections",
            ["Executive Summary", "Medical Plan Comparison", "Admin Fee Analysis", "Workers Comp Breakdown", "Cost Projections", "Recommendation"],
            default=["Executive Summary", "Medical Plan Comparison", "Admin Fee Analysis", "Workers Comp Breakdown", "Recommendation"],
        )
        report_format = st.radio("Export Format", ["PDF Report", "Excel Workbook", "Both"])
        st.markdown("---")
        generate = st.button("Generate Report", type="primary", use_container_width=True)

    with col_preview:
        st.markdown("#### Report Preview")
        if generate:
            progress = st.progress(0, text="Generating report...")
            steps = [
                (20, "Building executive summary..."),
                (40, "Compiling cost comparison tables..."),
                (60, "Rendering charts..."),
                (80, "Formatting output..."),
                (100, "Done"),
            ]
            for pct, msg in steps:
                time.sleep(0.3)
                progress.progress(pct, text=msg)

            st.success("Report generated successfully.")

            # Mock report preview
            best = min(quotes, key=lambda q: calc_total(q) if q["provider"] in report_providers else float("inf"))
            worst = max(quotes, key=lambda q: calc_total(q) if q["provider"] in report_providers else 0)

            st.markdown(f"""
---

**PEO QUOTE COMPARISON REPORT**
*Prepared for {client_name} | {len(report_providers)} Providers | 47 Employees*

---

**EXECUTIVE SUMMARY**

After analyzing {len(report_providers)} PEO provider quotes for {client_name}, our AI-powered analysis identifies **{best['provider']}** as the most cost-effective option with a total annual cost of **{fmt(calc_total(best))}**.

Compared to the highest-cost option ({worst['provider']} at {fmt(calc_total(worst))}), switching to {best['provider']} would save **{fmt(calc_total(worst) - calc_total(best))} annually** -- a **{((calc_total(worst) - calc_total(best)) / calc_total(worst) * 100):.1f}% reduction** in total PEO costs.

**KEY FINDINGS:**
- Medical premiums vary by up to {fmt(calc_annual_medical(worst) - calc_annual_medical(best))} annually across providers
- Admin fees range from ${min(q['admin_fee_per_employee_monthly'] for q in quotes):,.0f} to ${max(q['admin_fee_per_employee_monthly'] for q in quotes):,.0f} per employee per month
- Workers comp rates show significant variance on class code 5191 (Office Machine Install)
- {best['provider']} offers the best overall value across all cost categories

**RECOMMENDATION:**
Proceed with {best['provider']} ({best['medical_plans']['carrier']} medical) for optimal cost savings while maintaining comprehensive coverage. Consider negotiating admin fees with {worst['provider']} if their {worst['medical_plans']['carrier']} network is preferred by the client's workforce.

---
""")
            # Download buttons
            col_d1, col_d2 = st.columns(2)
            with col_d1:
                # Generate a mock CSV for download
                export_rows = []
                for q in quotes:
                    if q["provider"] in report_providers:
                        export_rows.append({
                            "Provider": q["provider"],
                            "Medical Annual": calc_annual_medical(q),
                            "Dental Annual": calc_annual_dental(q),
                            "Vision Annual": calc_annual_vision(q),
                            "Admin Annual": calc_annual_admin(q),
                            "Workers Comp Annual": calc_annual_wc(q),
                            "Additional Annual": calc_annual_additional(q),
                            "Total Annual": calc_total(q),
                        })
                export_df = pd.DataFrame(export_rows)
                csv_data = export_df.to_csv(index=False)
                st.download_button(
                    "Download CSV Export",
                    data=csv_data,
                    file_name=f"peo_comparison_{client_name.lower().replace(' ', '_')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            with col_d2:
                st.download_button(
                    "Download Report (Mock PDF)",
                    data=f"PEO Quote Comparison Report\n{client_name}\nGenerated by PEO Quote Analyzer\n\nThis is a demo export.",
                    file_name=f"peo_report_{client_name.lower().replace(' ', '_')}.txt",
                    mime="text/plain",
                    use_container_width=True,
                )
        else:
            st.info("Configure your report settings and click 'Generate Report' to preview.")

            # Show what the report will contain
            st.markdown("""
**Report includes:**
- Executive summary with AI-generated recommendation
- Side-by-side cost comparison across all categories
- Medical plan tier analysis
- Workers compensation rate breakdown by class code
- 12-month cost projection with inflation modeling
- Actionable recommendation with savings estimate

All figures are calculated from the extracted quote data using the same engine that powers the comparison dashboard.
""")

# ---------------------------------------------------------------------------
# Sidebar -- about
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### About")
    st.markdown("""
**PEO Quote Analyzer** uses Claude AI to automatically extract, structure, and compare PEO quotes from multiple providers.

**Capabilities:**
- PDF quote parsing via Claude API
- Structured data extraction (38+ fields)
- Side-by-side multi-provider comparison
- Cost projection modeling
- Professional report generation

**Supported Providers:**
- ADP TotalSource
- Paychex PEO
- Insperity
- TriNet
- Justworks
- Rippling PEO
- And more...

---
*Built with Streamlit + Claude API*
""")
