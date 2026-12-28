import tempfile
import unittest
from pathlib import Path
from consolidate import historical_status, read, write


class ConsolidationTests(unittest.TestCase):
    def test_failed_real_case_preserved(self):
        self.assertEqual(historical_status("FAIL_REAL","ESP32","BLE-SCAN"),"FAIL")

    def test_staging_is_not_real_even_with_multi_device(self):
        self.assertEqual(historical_status("NEW_PASS","SIMULATED/LOOPBACK","STAGE-04"),"PASS_STAGING")
        self.assertEqual(historical_status("BLOCKED_STAGING","ESP32","HW-06"),"BLOCKED")

    def test_operational_and_host_both_explicit(self):
        self.assertEqual(historical_status("PASS_LIVE","","SC-25"),"PASS_PRODUCTION")
        self.assertEqual(historical_status("PASS_HOST","native host","F02"),"PASS_HOST")
        self.assertEqual(historical_status("PARTIAL_REAL","ESP32","SC-09"),"PARTIAL")

    def test_csv_conserves_evidence_punctuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"registry.csv"
            values=[{"id":"SC","scope":"Dữ liệu, hai nguồn"},{"id":"FCM","risk":"A/B\npilot"}]
            write(p,values)
            rows=read(p)
            self.assertEqual(rows[0]["scope"],"Dữ liệu, hai nguồn")
            self.assertEqual(rows[1]["risk"],"A/B\npilot")
            self.assertEqual(rows[0]["risk"],"")


if __name__=="__main__":
    unittest.main()
