"""Run unchanged older pure regression functions using real temporary paths.

No pytest emulation: only functions requiring no fixture or a temporary path.
"""
import tempfile,unittest
from pathlib import Path
import test_rc668_mixed_store as store
import test_rc677_retry as retry
import test_rc702_auto_recovery_ledger as ledger
import test_rc654_completion_checkpoint as checkpoint
import test_rc676_recovery_ledger as region

class LegacyRecovery(unittest.TestCase):
    def temp(self,test):
        with tempfile.TemporaryDirectory() as t:test(Path(t))
    def test_roundtrip(self):self.temp(store.test_roundtrip_three_kinds)
    def test_empty_corrupt(self):self.temp(store.test_empty_group_resume_and_corruption)
    def test_missing_model(self):self.temp(store.test_missing_model_fail_closed)
    def test_bad_display(self):self.temp(store.test_bad_display_data_rejected)
    def test_retry_resume(self):self.temp(retry.test_retry_only_uncovered_resume)
    def test_retry_full(self):retry.test_full_coverage_no_retry()
    def test_cross_session(self):self.temp(ledger.test_cross_session_budget)
    def test_incomplete(self):self.temp(ledger.test_incomplete_or_proposal_never_persisted)
    def test_snapshot(self):self.temp(ledger.test_snapshot_and_corruption)
    def test_timing(self):self.temp(checkpoint.test_timing_roundtrip)
    def test_reviewed_resume(self):self.temp(checkpoint.test_reviewed_resume)
    def test_scope(self):self.temp(checkpoint.test_recovery_scope)
    def test_corruption(self):self.temp(checkpoint.test_corruption)
    def test_union(self):region.test_union_coverage_and_pending()
    def test_persistence(self):self.temp(region.test_persistence_and_empty)
