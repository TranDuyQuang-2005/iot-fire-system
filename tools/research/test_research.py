import unittest

from faults import ordering, simulate
from hybrid import features, stream, window
from integrate import compose, SafetyObservation


class CausalityTests(unittest.TestCase):
    def test_delayed_packet_cannot_enter_earlier_window(self):
        a=[(0,0,0,(22,50,0,0)),(1,1,3,(99,50,0,0))]
        rows,_=window(a,2)
        self.assertEqual([t for t,_ in rows],[0])
        self.assertEqual(features(rows,2,False)[0],22.)

    def test_gate_deduplicates_and_rejects_inconsistent_clock(self):
        entries=[(0,0,0,(22,50,0,0)),(0,0,1,(22,50,0,0)),(1,20,2,(31,50,0,0))]
        rows,quality=window(entries,3,gated=True)
        self.assertEqual(len(rows),1)
        self.assertLess(quality,1.)

    def test_fault_injection_does_not_modify_clean_rows(self):
        rows=[(84,(22.,50.,1.,2.))]
        self.assertEqual(stream(rows,"burst_loss"),[])
        self.assertEqual(stream(rows,"clean")[0][-1],rows[0][1])


class BoundariesTests(unittest.TestCase):
    def test_advisory_leaves_active_fire_and_outputs_untouched(self):
        active=SafetyObservation("FIRE",True,True,True)
        for gate in (True,False):
            advice=compose(active,.75,gate,.6)
            self.assertEqual(advice["rule_state"],"FIRE")
            self.assertTrue(all(advice["rule_output"].values()))
        self.assertEqual(compose(active,.75,False,.6)["advisory"],"UNAVAILABLE")

    def test_lost_ack_recovers_without_duplicate_commit(self):
        plain=simulate("lost_ack","retry_without_dedupe")
        safe=simulate("lost_ack","durable_idempotent")
        self.assertGreater(plain["commit_duplicates"],0)
        self.assertEqual(safe["commit_duplicates"],0)
        self.assertEqual(safe["ack_rate"],1)

    def test_old_telemetry_not_accepted_after_restart(self):
        self.assertTrue(ordering()[1]["matches_expected"])


if __name__=="__main__":
    unittest.main()
