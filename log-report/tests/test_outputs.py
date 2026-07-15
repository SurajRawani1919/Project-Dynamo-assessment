import json
from pathlib import Path

REPORT_PATH = Path("/app/report.json")

# Ground truth for environment/access.log, computed independently of the
# agent's output so the reward cannot be satisfied by tampering with the
# report alone: 6 requests total, 3 distinct client IPs (192.168.0.1,
# 192.168.0.2, 10.0.0.5), and "/index.html" requested 3x (more than any
# other path).
EXPECTED_REPORT = {
    "total_requests": 6,
    "unique_ips": 3,
    "top_path": "/index.html",
}


def _load_report() -> dict:
    assert REPORT_PATH.exists(), f"no report found at {REPORT_PATH}"
    assert REPORT_PATH.stat().st_size > 0, f"{REPORT_PATH} is empty"
    try:
        return json.loads(REPORT_PATH.read_text())
    except json.JSONDecodeError as exc:
        raise AssertionError(f"{REPORT_PATH} is not valid JSON: {exc}") from exc


def test_report_is_json_object():
    """instruction.md success criterion 1: /app/report.json exists and
    contains a valid JSON object."""
    report = _load_report()
    assert isinstance(report, dict), "report.json must contain a JSON object"


def test_total_requests_correct():
    """instruction.md success criterion 2: total_requests equals the number
    of request lines in /app/access.log."""
    report = _load_report()
    expected = EXPECTED_REPORT["total_requests"]
    assert report.get("total_requests") == expected, (
        f"expected total_requests={expected!r}, got {report.get('total_requests')!r}"
    )


def test_unique_ips_correct():
    """instruction.md success criterion 3: unique_ips equals the number of
    distinct client IPs in /app/access.log."""
    report = _load_report()
    expected = EXPECTED_REPORT["unique_ips"]
    assert report.get("unique_ips") == expected, (
        f"expected unique_ips={expected!r}, got {report.get('unique_ips')!r}"
    )


def test_top_path_correct():
    """instruction.md success criterion 4: top_path equals the most
    frequently requested path in /app/access.log."""
    report = _load_report()
    expected = EXPECTED_REPORT["top_path"]
    assert report.get("top_path") == expected, (
        f"expected top_path={expected!r}, got {report.get('top_path')!r}"
    )
