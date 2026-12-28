"""Regression tests for keyset completeness, retrospective episodes and causal features."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import pandas as pd

from benchmark import online_features, score_table
from export_history import History, export_table, instant
from history import Anchor, cluster, gas_episodes, organize, timed_window


class FakeReadAPI:
    def __init__(self,repeat=False):
        self.repeat=repeat
        self.data=[{"Id":n,"ReceivedAt":f"2026-12-28T01:{n:02}:00.42Z"} for n in (1,3,5,7)]

    def get(self,name,params=None,headers=None):
        params=dict(params or [])
        if params.get("order")=="Id.desc":
            return ([{"Id":self.data[-1]["Id"]}],{})
        lower=int(params.get("Id","gt.0").split(".")[-1])
        if params.get("Id","").startswith("lte"):
            lower=0
        if self.repeat:
            lower=0
        return ([row for row in self.data if row["Id"]>lower][:2],{})

    def count(self,table,params):
        return 0 if ("ReceivedAt","is.null") in params else len(self.data)


class ExportTests(unittest.TestCase):
    def test_variable_fraction_iso_is_supported_and_utc(self):
        stamp=instant("2026-12-28T12:50:42.42+07:00")
        self.assertEqual(stamp.isoformat(),"2026-12-28T05:50:42.420000+00:00")
        with self.assertRaises(ValueError):
            instant("2026-12-28T05:50:42")

    def test_short_page_is_not_mistaken_for_end_of_snapshot(self):
        with TemporaryDirectory() as dest:
            contract=History("SensorReadings","ReceivedAt",("Id","ReceivedAt"))
            result=export_table(FakeReadAPI(),contract,contract.fields,9,"2026-12-29T00:00:00Z",Path(dest),0.)
        self.assertEqual((result["rows"],result["pages"],result["max_id_in_scope"]),(4,2,7))

    def test_duplicate_in_next_page_cannot_produce_verified_file(self):
        with TemporaryDirectory() as dest:
            path=Path(dest)
            contract=History("SensorReadings","ReceivedAt",("Id","ReceivedAt"))
            with self.assertRaises(ValueError):
                export_table(FakeReadAPI(repeat=True),contract,contract.fields,9,"2026-12-29T00:00:00Z",path,0.)
            self.assertFalse((path/"SensorReadings.csv").exists())


def fixture():
    utc=pd.Timestamp("2026-12-28T05:50:00Z")
    offsets=[0,5,10,15,20,25,30,35,40,45,100,105,110,3600]
    return pd.DataFrame({"Id":range(len(offsets)),"ReceivedAt":[utc+pd.Timedelta(seconds=t) for t in offsets],
                         "SmokeRaw":[4095]*8+[150,4095,160,4095,4095,4095],"UptimeMs":np.arange(len(offsets))*5000,
                         "DhtQuality":"OK","DhtOk":True,"Temperature":25+np.arange(len(offsets))/100,
                         "Humidity":48+np.arange(len(offsets))/20,"SystemState":"NORMAL","FlameDetected":False})


class RecoveryTests(unittest.TestCase):
    def test_two_pulses_are_distinct_but_nearby_episode_anchors_group(self):
        d,typical=organize(fixture())
        pulses=gas_episodes(d,typical)
        self.assertEqual([(p["start"],p["recovered"]) for p in pulses],[(8,9),(10,11)])
        anchors=[Anchor(d.ReceivedAt.iloc[i],"gas_smoke","ADC_RAW_LE_2000","SENSOR_OBSERVATION") for i in (8,10)]
        self.assertEqual(len(cluster(anchors)),1)

    def test_gap_stays_missing(self):
        d,_=organize(fixture())
        stamp=d.ReceivedAt.iloc[-1]-pd.Timedelta(seconds=1000)
        window=timed_window(d,d.ReceivedAt.astype("int64").tolist(),stamp,stamp,300)
        self.assertEqual(len(window),0)


class AnalysisTests(unittest.TestCase):
    def test_changing_future_does_not_change_older_features(self):
        d,_=organize(fixture())
        features=online_features(d)
        changed=d.copy()
        changed.loc[8:,"SmokeRaw"]=222
        changed.loc[8:,"Temperature"]=80
        revised=online_features(changed)
        pd.testing.assert_frame_equal(features.iloc[:8],revised.iloc[:8])

    def test_boot_or_large_gap_starts_new_baseline(self):
        d,_=organize(fixture())
        features=online_features(d)
        self.assertTrue(features.adc_ready.iloc[8])
        self.assertFalse(features.adc_ready.iloc[-1])
        self.assertTrue(np.isnan(features.adc_deficit.iloc[-1]))

    def test_missing_channel_remains_explicit_in_the_feature_mask(self):
        d,_=organize(fixture())
        features=online_features(d,"mq2_dht_missing")
        self.assertTrue(features.mq_missing.all() and features.dht_missing.all())
        self.assertFalse(features.adc_ready.any() or features.dht_ready.any())

    def test_unknown_positive_retains_firmware_reference_count(self):
        d,_=organize(fixture())
        d.loc[8,"SystemState"]="WARNING"
        out={"demo":(np.full(len(d),np.nan),np.full(len(d),"UNKNOWN"))}
        owner={"start_utc":d.ReceivedAt.iloc[7].isoformat(),"end_utc":d.ReceivedAt.iloc[9].isoformat()}
        stats,_=score_table(d,out,"test",owner)
        self.assertEqual((stats[0]["fn"],stats[0]["coverage"],stats[0]["confirmed_positive_incidents"]),(1,0.,1))


if __name__=="__main__":
    unittest.main()
