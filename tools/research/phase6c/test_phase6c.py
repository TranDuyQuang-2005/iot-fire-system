import unittest

import numpy as np
import pandas as pd

from incidents import classify, mark_frames, session_groups
from reliability import policies, report
from uci_drift import details, probabilities


class IncidentTests(unittest.TestCase):
    @staticmethod
    def frame():
        d = pd.DataFrame({"ReceivedAt":pd.to_datetime(["2026-01-01T00:00:00Z","2026-01-01T00:00:10Z",
                                                      "2026-01-01T00:00:20Z"],utc=True),
                          "UptimeMs":[70_001,100,10_100],"Temperature":[25.,25.,25.],
                          "Humidity":[55.,55.,55.],"SmokeRaw":[4095.,4095.,4095.],
                          "FlameDetected":[False]*3,"FlameConfirmed":[False]*3,
                          "SystemState":["NORMAL","NORMAL","FIRE"],"Mode":["AUTO"]*3,
                          "FanOn":[False]*3,"PumpOn":[False]*3,"BuzzerOn":[False]*3,
                          "DhtQuality":["GOOD"]*3,"DhtOk":[True]*3,"WifiRssi":[-45]*3})
        return mark_frames(d)

    def test_alarm_reset_distinct_from_boot(self):
        d=self.frame().iloc[:1]
        x=classify(d,[{"core":True,"source":"command","kind":"RESET_ALARM","status":"ACKNOWLEDGED"}],
                   {"family":"reset"},d.iloc[:0])
        self.assertEqual(x["inferred"],"RESET_ACTIVITY")
        self.assertNotIn("SYSTEM_STARTUP",x["supporting_phenomena"])

    def test_firmware_fire_is_rule_observation(self):
        d=self.frame().iloc[-1:]
        x=classify(d,[{"core":True,"source":"event","kind":"FIRE_DETECTED"}],{"family":"safety_fire"},d.iloc[:0])
        self.assertEqual(x["inferred"],"RULE_REPORTED_FIRE")
        self.assertNotIn("FLAME_SENSOR_RESPONSE",x["supporting_phenomena"])
        self.assertTrue(any("physical fire" in note for note in x["alternatives"]))

    def test_context_does_not_promote_command(self):
        d=self.frame().iloc[:1]
        x=classify(d,[{"core":False,"source":"command","kind":"FAN_ON","status":"ACKNOWLEDGED"}],
                   {"family":"actuator_command"},d.iloc[:0])
        self.assertEqual(x["inferred"],"UNKNOWN")

    def test_unacknowledged_command_is_not_execution(self):
        d=self.frame().iloc[:1]
        x=classify(d,[{"core":True,"source":"command","kind":"PUMP_ON","status":"TIMEOUT"}],
                   {"family":"actuator_command"},d.iloc[:0])
        self.assertIn("PUMP_ON:TIMEOUT",x["observed"])
        self.assertEqual(x["inferred"],"UNKNOWN")

    def test_rail_without_adc_signal_leaves_smoke_warning_unresolved(self):
        d=self.frame().iloc[:1]
        x=classify(d,[{"core":True,"source":"event","kind":"SMOKE_WARNING"}],
                   {"family":"gas_smoke"},d.iloc[:0])
        self.assertEqual(x["inferred"],"UNKNOWN")
        self.assertEqual(x["observation_level"],"CONFIRMED_LOG_ACTIVITY")

    def test_boot_signature_and_no_output_edge_across_restart(self):
        d=self.frame()
        self.assertEqual(d.uptime_collapse.tolist(),[False,True,False])
        self.assertEqual(d.edge_SystemState.tolist(),[False,False,True])

    def test_shared_offline_observation_can_link_two_catalog_entries(self):
        def entry(identifier,family,ref):
            return {"incident_id":identifier,"family":family,"owner_annotation":{"same_trial_as":""},
                    "start":{"utc":"2026-01-01T00:00:00Z"},"end":{"utc":"2026-01-01T00:00:02Z"},
                    "timeline":[{"source":"event","core":True,"kind":"DEVICE_OFFLINE","ref":ref}]}
        a,b,c=entry("I1","network_gap","E1"),entry("I2","connectivity","E1"),entry("I3","connectivity","E2")
        groups,edges=session_groups([a,b,c])
        self.assertEqual(groups["I1"],groups["I2"])
        self.assertNotEqual(groups["I1"],groups["I3"])
        self.assertEqual(len(edges),1)


class MissingEvidenceTests(unittest.TestCase):
    def test_missing_or_large_gap_blocks_persistence(self):
        adc=[4095,150,150,float("nan"),140]
        result=policies(adc,[float("nan"),5.,45.,5.,5.])
        self.assertEqual(result["adc_two_samples"],[None,0,None,None,None])
        self.assertIsNone(result["adc_single"][3])

    def test_abstention_not_weak_negative(self):
        r=report([True,False],[None,None],[])
        self.assertEqual((r["weak_tn_scored"],r["unscored_weak_positive"],r["abstention"]),(0,1,2))
        self.assertIsNone(r["roc_auc_on_scored_weak"])

    def test_no_channels_no_decisions_or_auc(self):
        x=np.zeros((6,16,8))
        probs=probabilities({},x,tuple(range(16)))
        for result in probs.values():
            summary,matrix,_=details(np.arange(1,7),result,.4)
            self.assertEqual(summary["coverage"],0.)
            self.assertEqual(sum(row[-1] for row in matrix),6)
            self.assertIsNone(summary["macro_roc_auc"])


if __name__=="__main__":
    unittest.main()
