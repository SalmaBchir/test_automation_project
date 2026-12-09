"""Test-management documents generated from a real test run.

``framework.plugins.results_log`` writes ``reports/results.json`` at the end of every run. The
modules of this package read that file (and nothing else of the test framework) and produce the
documents a test manager expects: test cases, requirements traceability matrix, execution report
and completion report. Run ``python -m tools.test_management``.
"""
