"""Regression for cohort identity, unknown labels, grouping and annotation import."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from review import VERSION, components, dump, validate_export, inherited, spreadsheet_safe


COHORT={"cohort_sha256":"test-cohort","incidents":[{"incident_id":i} for i in ("I001","I002","I123")]}
ROW={"incident_id":"I001","labels":["FLAME_SENSOR_TEST","ALERT_FUNCTION_TEST"],"confidence":"HIGH",
     "notes":"Owner narrative","reference":"local event note","same_trial_as":"I002"}


class ReviewTests(unittest.TestCase):
    def accept(self,rows,cohort="test-cohort"):
        with TemporaryDirectory() as root:
            path=Path(root)/"annotations.json"
            dump(path,{"version":VERSION,"cohort_sha256":cohort,"annotations":rows})
            return validate_export(path,COHORT)

    def test_multi_label_and_reference_import(self):
        result=self.accept([ROW])[0]
        self.assertEqual(result["labels"],ROW["labels"])
        self.assertEqual(result["provenance"],"USER_CONFIRMED_WITH_REFERENCE")
        self.assertEqual(result["same_trial_as"],"I002")

    def test_import_cannot_change_confirmed_i123(self):
        overwritten={**inherited(),"labels":["ACTUAL_FIRE"]}
        self.assertEqual(self.accept([overwritten]),[])
        self.assertEqual(inherited()["labels"],["GAS_SENSOR_TEST"])

    def test_unknown_with_positive_rejected(self):
        with self.assertRaises(ValueError):
            self.accept([{**ROW,"labels":["UNKNOWN","ACTUAL_FIRE"]}])

    def test_different_snapshot_and_duplicates_rejected(self):
        with self.assertRaises(ValueError):
            self.accept([ROW],"another")
        with self.assertRaises(ValueError):
            self.accept([ROW,deepcopy(ROW)])

    def test_explicit_unknown_does_not_create_confirmation(self):
        result=self.accept([{**ROW,"labels":["UNKNOWN"],"confidence":"UNKNOWN"}])[0]
        self.assertEqual(result["provenance"],"UNKNOWN")

    def test_overlapping_sample_sets_collapse_transitively(self):
        groups=components({"I001":{1,2},"I002":{4},"I003":{2,4},"I004":{20}})
        self.assertEqual(groups["I001"],groups["I002"])
        self.assertEqual(groups["I002"],groups["I003"])
        self.assertNotEqual(groups["I004"],groups["I001"])

    def test_csv_notes_remain_passive(self):
        self.assertEqual(spreadsheet_safe("  =1+1"),"'  =1+1")
        self.assertEqual(spreadsheet_safe("note"),"note")


if __name__=="__main__":
    unittest.main()
