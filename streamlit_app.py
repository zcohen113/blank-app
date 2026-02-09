import streamlit as st
import pandas as pd
from quality_engine import run_quality_checks, get_summary_stats
from sample_data import generate_survey_responses, SURVEY_INFO, GRID_QUESTIONS, OPEN_ENDED_QUESTIONS

st.set_page_config(
    page_title="Survey Quality Review",
    page_icon="🔍",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------

if "responses" not in st.session_state:
    st.session_state.responses = generate_survey_responses()

if "results" not in st.session_state:
    st.session_state.results = run_quality_checks(
        st.session_state.responses, SURVEY_INFO
    )

if "removed_ids" not in st.session_state:
    st.session_state.removed_ids = set()

if "replacement_queue" not in st.session_state:
    st.session_state.replacement_queue = []


def refresh_results():
    """Re-run quality checks (called after data changes)."""
    st.session_state.results = run_quality_checks(
        st.session_state.responses, SURVEY_INFO
    )


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------

st.sidebar.title("Survey Quality Review")
st.sidebar.caption(f"Survey: {SURVEY_INFO['survey_name']}")
st.sidebar.caption(f"ID: {SURVEY_INFO['survey_id']}")
st.sidebar.divider()

page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "Flagged Responses", "Response Management"],
    label_visibility="collapsed",
)

# ---------------------------------------------------------------------------
# Helper to build a flat DataFrame from results
# ---------------------------------------------------------------------------

FLAG_TYPE_LABELS = {
    "profanity": "Profanity",
    "gibberish": "Gibberish",
    "straightliner": "Straightliner",
    "speeder": "Speeder",
    "duplicate": "Duplicate",
}

SEVERITY_COLORS = {
    "high": "🔴",
    "medium": "🟡",
    "low": "🟢",
}

RECOMMENDATION_LABELS = {
    "remove": "Remove",
    "review": "Review",
    "redact": "Redact",
    "keep": "Keep",
}


def results_to_dataframe(results, include_clean=False):
    """Convert results list to a flat pandas DataFrame for display."""
    rows = []
    for r in results:
        if not include_clean and not r["flags"]:
            continue
        if r["respondent_id"] in st.session_state.removed_ids:
            continue
        flag_type_str = ", ".join(
            FLAG_TYPE_LABELS.get(ft, ft) for ft in r["flag_types"]
        )
        flag_details = " | ".join(f["detail"] for f in r["flags"])
        rows.append({
            "Respondent ID": r["respondent_id"],
            "Timestamp": r["timestamp"],
            "Completion Time (s)": r["completion_time_seconds"],
            "Flag Types": flag_type_str if flag_type_str else "Clean",
            "Severity": f"{SEVERITY_COLORS.get(r['max_severity'], '')} {r['max_severity'].title()}",
            "Recommendation": RECOMMENDATION_LABELS.get(r["recommendation"], r["recommendation"]),
            "Details": flag_details if flag_details else "-",
            "_raw_severity": r["max_severity"],
            "_raw_recommendation": r["recommendation"],
            "_respondent_id": r["respondent_id"],
        })
    return pd.DataFrame(rows)


# =====================================================================
# PAGE: Dashboard
# =====================================================================

if page == "Dashboard":
    st.title("Survey Quality Dashboard")
    st.caption(
        f"{SURVEY_INFO['survey_name']}  •  "
        f"{SURVEY_INFO['launched']} to {SURVEY_INFO['closed']}  •  "
        f"Client: {SURVEY_INFO['client']}"
    )

    results = st.session_state.results
    stats = get_summary_stats(results)

    # --- Top-level metrics ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Responses", stats["total_responses"])
    col2.metric("Flagged", stats["flagged_responses"],
                delta=f"{stats['flagged_pct']:.1f}%", delta_color="inverse")
    col3.metric("Clean", stats["clean_responses"])
    removed_count = len(st.session_state.removed_ids)
    col4.metric("Removed", removed_count)

    st.divider()

    # --- Flags by type ---
    st.subheader("Flags by Type")
    type_cols = st.columns(5)
    for i, (flag_type, label) in enumerate(FLAG_TYPE_LABELS.items()):
        count = stats["by_type"].get(flag_type, 0)
        type_cols[i].metric(label, count)

    # --- Bar chart of flag types ---
    if stats["by_type"]:
        chart_data = pd.DataFrame({
            "Flag Type": [FLAG_TYPE_LABELS.get(k, k) for k in stats["by_type"]],
            "Count": list(stats["by_type"].values()),
        })
        st.bar_chart(chart_data, x="Flag Type", y="Count")

    st.divider()

    # --- Severity and recommendation breakdown ---
    left, right = st.columns(2)

    with left:
        st.subheader("By Severity")
        for sev in ["high", "medium", "low"]:
            count = stats["by_severity"].get(sev, 0)
            st.write(f"{SEVERITY_COLORS.get(sev, '')} **{sev.title()}**: {count}")

    with right:
        st.subheader("By Recommendation")
        for rec in ["remove", "review", "redact", "keep"]:
            count = stats["by_recommendation"].get(rec, 0)
            st.write(f"**{rec.title()}**: {count}")

    st.divider()

    # --- Survey context ---
    st.subheader("Survey Configuration")
    config_col1, config_col2 = st.columns(2)
    with config_col1:
        st.write("**Grid Questions (straightline detection)**")
        for qid, q in GRID_QUESTIONS.items():
            st.write(f"- **{qid}**: {q['text']} ({len(q['items'])} items)")
    with config_col2:
        st.write("**Open-Ended Questions (profanity/gibberish detection)**")
        for qid, q in OPEN_ENDED_QUESTIONS.items():
            st.write(f"- **{qid}**: {q}")


# =====================================================================
# PAGE: Flagged Responses
# =====================================================================

elif page == "Flagged Responses":
    st.title("Flagged Responses")

    results = st.session_state.results
    stats = get_summary_stats(results)

    # --- Filters ---
    with st.expander("Filters", expanded=True):
        filter_cols = st.columns(3)
        with filter_cols[0]:
            selected_types = st.multiselect(
                "Flag Type",
                options=list(FLAG_TYPE_LABELS.values()),
                default=list(FLAG_TYPE_LABELS.values()),
            )
        with filter_cols[1]:
            selected_severities = st.multiselect(
                "Severity",
                options=["High", "Medium", "Low"],
                default=["High", "Medium", "Low"],
            )
        with filter_cols[2]:
            selected_recs = st.multiselect(
                "Recommendation",
                options=["Remove", "Review", "Redact"],
                default=["Remove", "Review", "Redact"],
            )

    # Build filtered dataframe
    df = results_to_dataframe(results)

    if df.empty:
        st.info("No flagged responses to display.")
    else:
        # Apply filters
        type_map_inv = {v: k for k, v in FLAG_TYPE_LABELS.items()}
        selected_type_keys = {type_map_inv.get(t, t) for t in selected_types}
        selected_sev_lower = {s.lower() for s in selected_severities}
        selected_rec_lower = {s.lower() for s in selected_recs}

        mask = (
            df["_raw_severity"].isin(selected_sev_lower)
            & df["_raw_recommendation"].isin(selected_rec_lower)
        )
        # Type filter: check if any of the response's flag types match selected
        type_mask = df["Flag Types"].apply(
            lambda ft_str: any(
                FLAG_TYPE_LABELS.get(k, k) in ft_str for k in selected_type_keys
            )
        )
        mask = mask & type_mask
        filtered_df = df[mask]

        st.write(f"Showing **{len(filtered_df)}** of {len(df)} flagged responses")

        # Display table
        display_cols = [
            "Respondent ID", "Timestamp", "Completion Time (s)",
            "Flag Types", "Severity", "Recommendation", "Details",
        ]
        st.dataframe(
            filtered_df[display_cols],
            use_container_width=True,
            hide_index=True,
        )

    # --- Detail view for a specific respondent ---
    st.divider()
    st.subheader("Inspect Response")

    flagged_ids = [
        r["respondent_id"] for r in results
        if r["flags"] and r["respondent_id"] not in st.session_state.removed_ids
    ]

    if flagged_ids:
        selected_id = st.selectbox("Select Respondent ID", options=sorted(set(flagged_ids)))

        if selected_id:
            # Find the result for this respondent
            match = next(r for r in results if r["respondent_id"] == selected_id)

            detail_left, detail_right = st.columns([2, 1])

            with detail_right:
                st.write("**Flags**")
                for flag in match["flags"]:
                    sev_icon = SEVERITY_COLORS.get(flag["severity"], "")
                    st.warning(
                        f"{sev_icon} **{FLAG_TYPE_LABELS.get(flag['type'], flag['type'])}** "
                        f"({flag['severity']})\n\n"
                        f"{flag['detail']}\n\n"
                        f"Recommendation: **{flag['recommendation'].title()}**"
                    )

            with detail_left:
                st.write("**Open-Ended Answers**")
                resp_data = match["response_data"]
                for qid, question_text in OPEN_ENDED_QUESTIONS.items():
                    answer = resp_data.get(qid, "")
                    # Highlight flagged questions
                    flagged_qs = {f["question"] for f in match["flags"]}
                    if qid in flagged_qs:
                        st.error(f"**{qid}**: {question_text}\n\n> {answer}")
                    else:
                        st.write(f"**{qid}**: {question_text}\n\n> {answer}")

                st.write("**Grid Answers**")
                for qid, q_info in GRID_QUESTIONS.items():
                    grid_data = resp_data.get(qid, {})
                    flagged_qs = {f["question"] for f in match["flags"]}
                    if qid in flagged_qs:
                        st.error(f"**{qid}**: {q_info['text']}")
                    else:
                        st.write(f"**{qid}**: {q_info['text']}")
                    if isinstance(grid_data, dict):
                        grid_df = pd.DataFrame(
                            list(grid_data.items()), columns=["Item", "Rating"]
                        )
                        st.dataframe(grid_df, hide_index=True, use_container_width=True)
    else:
        st.info("No flagged responses remaining.")


# =====================================================================
# PAGE: Response Management
# =====================================================================

elif page == "Response Management":
    st.title("Response Management")

    results = st.session_state.results
    stats = get_summary_stats(results)

    # --- Bulk actions ---
    st.subheader("Remove Flagged Responses")

    st.write(
        "Select criteria to bulk-remove responses. Removed responses will be "
        "excluded from the dataset and added to the replacement queue."
    )

    action_cols = st.columns(2)

    with action_cols[0]:
        st.write("**Remove by recommendation**")
        if st.button("Remove all 'Remove' recommendations", type="primary"):
            for r in results:
                if r["recommendation"] == "remove" and r["respondent_id"] not in st.session_state.removed_ids:
                    st.session_state.removed_ids.add(r["respondent_id"])
                    st.session_state.replacement_queue.append(r["respondent_id"])
            st.success("Responses marked for removal.")
            st.rerun()

        if st.button("Remove all 'High' severity"):
            for r in results:
                if r["max_severity"] == "high" and r["respondent_id"] not in st.session_state.removed_ids:
                    st.session_state.removed_ids.add(r["respondent_id"])
                    st.session_state.replacement_queue.append(r["respondent_id"])
            st.success("High severity responses marked for removal.")
            st.rerun()

    with action_cols[1]:
        st.write("**Remove by flag type**")
        for flag_type, label in FLAG_TYPE_LABELS.items():
            if st.button(f"Remove all {label}", key=f"remove_{flag_type}"):
                for r in results:
                    if flag_type in r["flag_types"] and r["respondent_id"] not in st.session_state.removed_ids:
                        st.session_state.removed_ids.add(r["respondent_id"])
                        st.session_state.replacement_queue.append(r["respondent_id"])
                st.success(f"All {label} responses marked for removal.")
                st.rerun()

    st.divider()

    # --- Individual removal ---
    st.subheader("Remove Individual Response")
    flagged_ids = sorted(set(
        r["respondent_id"] for r in results
        if r["flags"] and r["respondent_id"] not in st.session_state.removed_ids
    ))

    if flagged_ids:
        remove_id = st.selectbox(
            "Select Respondent ID to remove",
            options=flagged_ids,
            key="individual_remove",
        )
        if remove_id:
            match = next(r for r in results if r["respondent_id"] == remove_id)
            st.write(
                f"**Flags**: {', '.join(FLAG_TYPE_LABELS.get(ft, ft) for ft in match['flag_types'])} | "
                f"**Severity**: {match['max_severity'].title()} | "
                f"**Recommendation**: {match['recommendation'].title()}"
            )
            for flag in match["flags"]:
                st.caption(flag["detail"])

            if st.button("Remove this response", type="primary", key="remove_single"):
                st.session_state.removed_ids.add(remove_id)
                st.session_state.replacement_queue.append(remove_id)
                st.success(f"Respondent {remove_id} removed.")
                st.rerun()
    else:
        st.info("No flagged responses available for removal.")

    st.divider()

    # --- Replacement queue ---
    st.subheader("Replacement Queue")
    st.write(
        "Removed responses need to be replaced with new panelists that match "
        "the sample criteria. The queue below tracks responses pending replacement."
    )

    removed_count = len(st.session_state.removed_ids)
    replaced_count = 0  # In a real system this would track actual replacements

    queue_col1, queue_col2, queue_col3 = st.columns(3)
    queue_col1.metric("Removed", removed_count)
    queue_col2.metric("Pending Replacement", removed_count - replaced_count)
    queue_col3.metric("Replaced", replaced_count)

    if st.session_state.removed_ids:
        removed_details = []
        for rid in st.session_state.removed_ids:
            match = next((r for r in results if r["respondent_id"] == rid), None)
            if match:
                removed_details.append({
                    "Respondent ID": rid,
                    "Flag Types": ", ".join(
                        FLAG_TYPE_LABELS.get(ft, ft) for ft in match["flag_types"]
                    ),
                    "Original Severity": match["max_severity"].title(),
                    "Status": "Pending Replacement",
                })
        if removed_details:
            st.dataframe(
                pd.DataFrame(removed_details),
                use_container_width=True,
                hide_index=True,
            )

        st.divider()
        if st.button("Reset all removals", type="secondary"):
            st.session_state.removed_ids = set()
            st.session_state.replacement_queue = []
            st.success("All removals have been reset.")
            st.rerun()
    else:
        st.info("No responses have been removed yet.")
