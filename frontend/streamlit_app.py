
import streamlit as st
import httpx
import pandas as pd

API_BASE_URL = "https://arvyn-gflo.onrender.com"


def fetch_api_data(endpoint: str):
    """Fetch JSON data from Arvyn's FastAPI backend."""
    try:
        response = httpx.get(
            f"{API_BASE_URL}{endpoint}",
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json(), None
    except httpx.HTTPError as exc:
        return None, str(exc)


st.set_page_config(
    page_title="Arvyn | Compliance Intelligence",
    page_icon="ðŸ›¡ï¸",
    layout="wide",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        .hero {
            padding: 1.5rem;
            border-radius: 14px;
            background: linear-gradient(120deg, #10243a, #234c65);
            color: white;
            margin-bottom: 1.5rem;
        }
        .hero p {
            color: #d7e5ef;
            margin-bottom: 0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("# ðŸ›¡ï¸ Arvyn")
    st.caption("Compliance Intelligence")
    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Dashboard",
            "Regulatory Requirements",
            "Evidence & Checks",
            "Evidence-to-Requirement Matching",
            "Human Review",
        ],
    )

    st.divider()
    st.caption("MVP â€¢ Human-led compliance decisions")

st.markdown(
    """
    <div class="hero">
        <h1>Compliance Intelligence</h1>
        <p>Understand requirements. Track evidence. Keep humans in control.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.title(page)

if page == "Dashboard":
    st.write("Your compliance workspace at a glance.")


    requirements_data, requirements_error = fetch_api_data("/requirements")
    checks_data, checks_error = fetch_api_data("/compliance-checks")
    health_data, health_error = fetch_api_data("/health")

    col1, col2, col3, col4 = st.columns(4)

    if requirements_data is not None:
        col1.metric("Requirements", requirements_data.get("count", 0))
    else:
        col1.metric("Requirements", "Unavailable")

    if checks_data is not None:
        checks = checks_data.get("compliance_checks", [])
        col2.metric("Pending Reviews", sum(
            1 for check in checks
            if str(check.get("assessment_status", "")).lower()
            == "requires_manual_review"
        ))
        col3.metric("Evidence Checks", checks_data.get("count", len(checks)))
    else:
        col2.metric("Pending Reviews", "Unavailable")
        col3.metric("Evidence Checks", "Unavailable")

    if health_error is None:
        col4.metric("API Status", "Online")
    else:
        col4.metric("API Status", "Offline")


    st.subheader("Welcome to Arvyn")
    st.info(
        "This dashboard is being connected to your existing "
        "FastAPI backend. No compliance decisions are made automatically."
    )

    left, right = st.columns(2)

    with left:
        st.markdown("### Regulatory requirements")
        st.write("Browse requirements and trace them to their source pages.")

    with right:
        st.markdown("### Human review")
        st.write("Inspect evidence assessments and review their status.")


elif page == "Regulatory Requirements":
    st.write("Browse regulatory requirements and trace them to their source.")

    requirements_data, requirements_error = fetch_api_data("/requirements")

    if requirements_error:
        st.error(f"Could not load requirements: {requirements_error}")
    else:
        requirements = requirements_data.get("requirements", [])

        st.caption(
            f"Showing {len(requirements)} requirements Â· "
            f"Validation status: {requirements_data.get('validation_status', 'Unknown')}"
        )

        search = st.text_input(
            "Search requirements",
            placeholder="Search identifier, clause, text, or category...",
        )

        filtered = [
            item for item in requirements
            if search.lower() in " ".join(
                str(item.get(field, ""))
                for field in (
                    "requirement_identifier",
                    "clause_reference",
                    "original_text",
                    "category",
                    "source_page",
                    "source_line",
                )
            ).lower()
        ]

        st.caption(f"{len(filtered)} matching requirements")


        if filtered:
            for item in filtered:
                identifier = item.get(
                    "requirement_identifier",
                    "Unknown requirement",
                )

                with st.expander(
                    f"{identifier} â€” "
                    f"Clause: {item.get('clause_reference') or 'Unknown'}"
                ):
                    st.write("**Requirement text**")
                    st.write(
                        item.get("original_text")
                        or "No requirement text available."
                    )

                    st.write("**Source details**")
                    st.write(f"ID: {item.get('id', 'Unknown')}")
                    st.write(
                        f"Category: {item.get('category') or 'Unknown'}"
                    )
                    st.write(
                        f"Source page: {item.get('source_page') or 'Unknown'}"
                    )
                    st.write(
                        f"Source line: {item.get('source_line') or 'Unknown'}"
                    )
        else:
            st.info("No requirements match your search.")

elif page == "Evidence-to-Requirement Matching":
    st.write(
        "Find potentially relevant regulatory requirements "
        "for human review."
    )

    evidence_description = st.text_area(
        "Evidence description",
        placeholder=(
            "Example: Customer identity verification records "
            "are maintained and reviewed."
        ),
    )

    if st.button("Find candidate requirements"):
        if not evidence_description.strip():
            st.warning("Please enter an evidence description.")
        else:
            try:
                response = httpx.post(
                    f"{API_BASE_URL}/requirements/match",
                    json={"evidence_description": evidence_description},
                    timeout=10.0,
                )
                response.raise_for_status()
                result = response.json()

                st.info(
                    "These are preliminary text-matching suggestions. "
                    "A human reviewer must verify their relevance."
                )

                st.write(
                    "Automated legal decision:",
                    result.get("automated_legal_decision", False),
                )

                matches = result.get("matches", [])
                st.write(f"Candidate requirements: {len(matches)}")

                if matches:
                    for index, item in enumerate(matches, start=1):
                        with st.expander(
                            f"{index}. {item.get('requirement_identifier', 'Unknown requirement')}"
                        ):
                            st.write("**Requirement text**")
                            st.write(item.get("requirement_text", "Unavailable"))

                            st.write(
                                "**Similarity score:**",
                                item.get("similarity_score", 0),
                            )

                            st.write(
                                "**Human review required:**",
                                item.get("review_required", True),
                            )
                else:
                    st.warning(
                        "No text-overlap candidates found. "
                        "This does not establish that no requirement applies."
                    )

            except httpx.HTTPError as exc:
                st.error(f"Could not match requirements: {exc}")

elif page == "Evidence & Checks":
    st.write("Review compliance checks and their supporting evidence.")

    checks_data, checks_error = fetch_api_data("/compliance-checks")

    if checks_error:
        st.error(f"Could not load compliance checks: {checks_error}")
    else:
        checks = checks_data.get("compliance_checks", [])

        st.caption(f"Total compliance checks: {checks_data.get('count', len(checks))}")

        if checks:
            st.dataframe(
                checks,
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No compliance checks found.")



elif page == "Human Review":
    st.write("Inspect evidence assessments and record human review decisions.")

    checks_data, checks_error = fetch_api_data("/compliance-checks")

    if checks_error:
        st.error(f"Could not load assessment records: {checks_error}")
    else:
        checks = checks_data.get("compliance_checks", [])

        # Load review history once per check so completed reviews leave the queue.
        review_history_by_check = {}
        reviewed_check_ids = set()

        for check in checks:
            check_id = check.get("id")
            if check_id is None:
                continue

            try:
                history_response = httpx.get(
                    f"{API_BASE_URL}/compliance-checks/{check_id}/human-reviews",
                    timeout=10.0,
                )
                history_response.raise_for_status()
                history = history_response.json().get("human_reviews", [])
                review_history_by_check[check_id] = history

                if history:
                    reviewed_check_ids.add(check_id)

            except httpx.HTTPError as exc:
                review_history_by_check[check_id] = None
                st.warning(
                    f"Could not load review history for Check #{check_id}: {exc}"
                )
                # Export all assessments and their latest human-review details.
        export_rows = []

        for check in checks:
            check_id = check.get("id")
            history = review_history_by_check.get(check_id) or []

            latest_review = (
                max(
                    history,
                    key=lambda review: review.get("created_at") or "",
                )
                if history
                else {}
            )

            export_rows.append(
                {
                    "Check ID": check_id,
                    "Requirement ID": check.get("requirement_id"),
                    "Requirement Identifier": check.get(
                        "requirement_identifier"
                    ),
                    "Requirement": check.get("requirement_text"),
                    "Evidence": check.get("evidence_description"),
                    "Assessment Status": check.get("assessment_status"),
                    "Review Decision": latest_review.get("decision"),
                    "Reviewer": latest_review.get("reviewer_name"),
                    "Review Notes": latest_review.get("reviewer_notes"),
                    "Review Timestamp": latest_review.get("created_at"),
                }
            )

        if export_rows:
            export_df = pd.DataFrame(export_rows)

            st.download_button(
                label="Download assessments as CSV",
                data=export_df.to_csv(index=False).encode("utf-8"),
                file_name="compliance_assessments.csv",
                mime="text/csv",
            )
        else:
            st.info("No assessments available to export.")
        st.subheader("Pending human reviews")

        pending = [
            check for check in checks
            if str(check.get("assessment_status", "")).lower()
            == "requires_manual_review"
            and check.get("id") not in reviewed_check_ids
        ]

        st.metric("Awaiting human review", len(pending))

        if not pending:
            st.info("No assessments are currently awaiting human review.")

        for check in pending:
            check_id = check.get("id")

            with st.expander(
                f"Check #{check_id} â€” "
                f"Requirement #{check.get('requirement_id', 'Unknown')}"
            ):
                st.write("**Regulatory requirement**")
                st.write(
                    check.get("requirement_text")
                    or "Requirement text unavailable."
                )

                st.caption(
                    f"Identifier: {check.get('requirement_identifier', 'Unknown')} "
                    f"| Source page: {check.get('requirement_source_page', 'Unknown')}"
                )

                st.write("**Evidence description**")
                st.write(check.get("evidence_description", "Unavailable"))

                st.write("**Assessment notes**")
                st.write(
                    check.get("assessment_notes")
                    or "No assessment notes available."
                )

                st.divider()
                st.write("### Record human decision")

                with st.form(f"human_review_form_{check_id}"):
                    decision = st.selectbox(
                        "Review decision",
                        [
                            "supported",
                            "not_supported",
                            "additional_evidence_required",
                        ],
                    )

                    reviewer_name = st.text_input(
                        "Reviewer name",
                        placeholder="Enter reviewer name",
                    )

                    reviewer_notes = st.text_area(
                        "Reviewer notes",
                        placeholder="Explain your findings and supporting reasons...",
                    )

                    submitted = st.form_submit_button("Submit human review")

                    if submitted:
                        if not reviewer_name.strip():
                            st.warning("Please enter the reviewer name.")
                        elif not reviewer_notes.strip():
                            st.warning("Please enter reviewer notes.")
                        else:
                            try:
                                response = httpx.post(
                                    f"{API_BASE_URL}/compliance-checks/"
                                    f"{check_id}/human-review",
                                    json={
                                        "decision": decision,
                                        "reviewer_name": reviewer_name.strip(),
                                        "reviewer_notes": reviewer_notes.strip(),
                                    },
                                    timeout=10.0,
                                )

                                response.raise_for_status()
                                st.success("Human review saved successfully.")
                                st.rerun()

                            except httpx.HTTPError as exc:
                                st.error(f"Could not save human review: {exc}")

                st.divider()
                st.write("### Review history")

                try:
                    history = review_history_by_check.get(check_id)

                    if history:
                        for review in history:
                            st.markdown(
                                f"**Decision:** `{review.get('decision', 'Unknown')}`"
                            )
                            st.write(
                                f"**Reviewer:** {review.get('reviewer_name', 'Unknown')}"
                            )
                            st.write(
                                f"**Notes:** {review.get('reviewer_notes', 'None')}"
                            )
                            st.caption(
                                f"Recorded: {review.get('created_at', 'Unknown')}"
                            )
                            st.divider()
                    else:
                        st.info("No human reviews recorded yet.")

                except httpx.HTTPError as exc:
                    st.error(f"Could not load review history: {exc}")

    st.subheader("Reviewed assessments")

    reviewed_checks = [
        check for check in checks
        if check.get("id") in reviewed_check_ids
    ]

    if reviewed_checks:
        for check in reviewed_checks:
            check_id = check.get("id")
            status = check.get("assessment_status", "Unknown")
            history = review_history_by_check.get(check_id) or []

            with st.expander(
                f"Check #{check_id} — {status} — Human review recorded"
            ):
                if history:
                    for review in history:
                        st.markdown(
                            f"**Decision:** `{review.get('decision', 'Unknown')}`"
                        )
                        st.write(
                            f"**Reviewer:** {review.get('reviewer_name', 'Unknown')}"
                        )
                        st.write(
                            f"**Notes:** {review.get('reviewer_notes', 'None')}"
                        )
                        st.caption(
                            f"Recorded: {review.get('created_at', 'Unknown')}"
                        )
                        st.divider()
                else:
                    st.info("Review history unavailable.")

    else:
        st.info("No human reviews have been recorded yet.")

    st.subheader("Other assessment records")

    other_checks = [
        check for check in checks
        if str(check.get("assessment_status", "")).lower()
        != "requires_manual_review"
    ]

    if other_checks:
        for check in other_checks:
            st.write(
                f"Check #{check.get('id')} â€” "
                f"{check.get('assessment_status', 'Unknown')}"
            )
    else:
        st.info("No other assessment records.")

st.divider()
st.caption("Arvyn â€¢ Regulatory traceability with human oversight")
