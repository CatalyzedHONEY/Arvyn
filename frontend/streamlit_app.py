
import streamlit as st
import httpx

API_BASE_URL = "http://127.0.0.1:8000"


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
    page_icon="🛡️",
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
    st.markdown("# 🛡️ Arvyn")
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
    st.caption("MVP • Human-led compliance decisions")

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
            if str(check.get("status", "")).lower() == "pending"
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
            f"Showing {len(requirements)} requirements · "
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
            st.dataframe(
                [
                    {
                        "ID": item.get("id"),
                        "Requirement": item.get("requirement_identifier"),
                        "Clause": item.get("clause_reference"),
                        "Category": item.get("category"),
                        "Source page": item.get("source_page"),
                        "Source line": item.get("source_line"),
                        "Text": item.get("original_text"),
                    }
                    for item in filtered
                ],
                use_container_width=True,
                hide_index=True,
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
                    json={"assessment_notes": evidence_description},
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
    st.write("Inspect evidence assessments and review their status.")

    checks_data, checks_error = fetch_api_data("/compliance-checks")

    if checks_error:
        st.error(f"Could not load assessment records: {checks_error}")
    else:
        checks = checks_data.get("compliance_checks", [])

        if not checks:
            st.info("No assessment records are available yet.")
        else:
            pending = [
                check for check in checks
                if str(check.get("assessment_status", "")).lower()
                == "requires_manual_review"
            ]

            st.metric("Awaiting human review", len(pending))
            st.caption(
                "These records require human inspection. "
                "Arvyn does not automatically determine compliance."
            )

            for check in pending:
                with st.expander(
                    f"Check #{check.get('id', 'Unknown')} — "
                    f"Requirement #{check.get('requirement_id', 'Unknown')}"
                ):
                    st.write("**Assessment status**")
                    st.warning(
                        check.get("assessment_status", "Unknown")
                    )

                    st.write("**Regulatory requirement**")
                    st.write(
                        check.get("requirement_text")
                        or "Requirement text unavailable."
                    )

                    st.caption(
                        f"Identifier: "
                        f"{check.get('requirement_identifier') or 'Unknown'}"
                        f" | Clause: "
                        f"{check.get('requirement_clause') or 'Unknown'}"
                        f" | Source page: "
                        f"{check.get('requirement_source_page') or 'Unknown'}"
                    )

                    st.write("**Evidence description**")
                    st.write(
                        check.get("evidence_description")
                        or "No description provided."
                    )


                    st.write("**Review notes**")
                    st.write(
                        check.get("assessment_notes")
                        or "No review notes available."
                    )

            other_checks = [
                check for check in checks
                if str(check.get("assessment_status", "")).lower()
                != "requires_manual_review"
            ]

            if other_checks:
                st.subheader("Other assessment records")
                st.dataframe(
                    other_checks,
                    width="stretch",
                    hide_index=True,
                )


st.divider()
st.caption("Arvyn • Regulatory traceability with human oversight")
