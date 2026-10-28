import json
from pathlib import Path


BASE_DIR = Path("data/regulatory")


def load_json(filename):
    path = BASE_DIR / filename
    return json.loads(path.read_text(encoding="utf-8"))


def test_all_45_candidates_are_present():
    data = load_json("rbi_kyc_footnote_batch_review.json")

    assert len(data["candidates"]) == 45


def test_candidate_locations_are_unique():
    data = load_json("rbi_kyc_footnote_batch_review.json")

    locations = [
        (
            record["source_page"],
            record["source_line"],
            record["suspected_footnote_number"],
        )
        for record in data["candidates"]
    ]

    assert len(locations) == len(set(locations))


def test_original_lines_match_extracted_source():
    review = load_json("rbi_kyc_footnote_batch_review.json")
    pages = load_json("rbi_kyc_pages.json")

    page_texts = {
        page["page_number"]: page["text"].splitlines()
        for page in pages
    }

    for record in review["candidates"]:
        lines = page_texts[record["source_page"]]
        source_line = lines[record["source_line"] - 1]

        assert source_line == record["original_line"]


def test_no_automatic_corrections_were_applied():
    summary = load_json("rbi_kyc_footnote_validation_summary.json")

    assert summary["automatic_corrections_applied"] == 0
    assert summary["original_source_text_modified"] is False


def test_all_review_candidates_have_a_decision():
    data = load_json("rbi_kyc_footnote_batch_review.json")

    allowed_decisions = {
        "visually_supported_pending_final_audit",
        "pending_manual_review",
    }

    for record in data["candidates"]:
        assert record["review_decision"] in allowed_decisions


def test_validation_summary_counts_are_consistent():
    summary = load_json("rbi_kyc_footnote_validation_summary.json")

    assert summary["audit_candidate_count"] == 45
    assert summary["preview_candidate_count"] == 45
    assert summary["manual_review_record_count"] == 45
    assert summary["batch_review_record_count"] == 45
    assert summary["unique_candidate_locations"] == 45
    assert summary["original_lines_matching_extracted_source"] == 45