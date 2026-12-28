"""Regression tests for timing, selective predictions and durable ACK."""

import unittest
from unittest.mock import Mock

import numpy as np

from cross_domain import Packet, decision, estimates, fault, representation
from evaluate import measure
from queue_phase5 import Event, choose, pareto, Pending, simulate
from twin_safety import invariant_checks


class CausalityTests(unittest.TestCase):
    def history(self):
        return [Packet(t,t,t,(25+t/24,55-t/12)) for t in range(121)]

    def test_late_packet_cannot_change_earlier_features(self):
        data=self.history()
        features,quality=representation(data,120)
        augmented=data+[Packet(140,117,121,(80.,0.))]
        np.testing.assert_array_equal(representation(augmented,120)[0],features)
        np.testing.assert_array_equal(representation(augmented,120)[1],quality)

    def test_one_failed_channel_preserves_the_other(self):
        data=self.history()
        _,quality=representation(fault(data,"invalid_temp"),120)
        self.assertEqual(quality[0],0.)
        self.assertGreater(quality[1],.4)
        classifier=Mock()
        classifier.predict_proba.return_value=np.array([[.4,.6]])
        model={"rf":classifier,"experts":[classifier,classifier],"limits":np.array([1.,1.])}
        self.assertIsNotNone(estimates(model,fault(data,"missing_humidity"),120)[2])

    def test_unknown_remains_explicit_and_counts_as_missed_fire(self):
        self.assertEqual(decision(None,.5),"UNKNOWN")
        counts=measure([{"label":1,"score":None,"decision":"UNKNOWN"},
                        {"label":0,"score":.1,"decision":"NO_ALERT"}])
        self.assertEqual((counts["unknown_fire"],counts["fn"],counts["accepted_fn"]),(1,1,0))


class QueueTests(unittest.TestCase):
    def test_reboot_between_commit_and_ack_retains_logical_record(self):
        events=[Event(0,0,True)]
        deliveries,obs=simulate(events,"durable_fifo",4,ack_delay=6,reboot=2)
        self.assertEqual((len(deliveries),obs["ack"],obs["duplicate_commits"]),(1,1,0))
        self.assertEqual(obs["acks_in_flight_at_reboot"],1)
        self.assertEqual(obs["duplicates_blocked"],1)

    def test_workload_bound_and_admission_prefer_severe(self):
        events=[Event(i,i,i in (9,10)) for i in range(15)]
        _,a=simulate(events,"durable_fifo",8,(0,12))
        _,b=simulate(events,"static_reserve",8,(0,12))
        self.assertLess(b["critical_lost"],a["critical_lost"])
        self.assertLessEqual(b["peak_slots"],8)
        self.assertEqual(b["ack"],b["committed"])

    def test_age_bound_serves_ordinary_when_available(self):
        queue={0:Pending(Event(0,0,False),0),1:Pending(Event(1,20,True),20)}
        self.assertTrue(choose(queue,20,"static_reserve",0).event.critical)
        self.assertFalse(choose(queue,22,"age_bounded_reserve",0).event.critical)

    def test_frontier_drops_dominated_policy_in_matched_group(self):
        rows=[dict(workload="x",capacity=4,policy=p,critical_lost=a,total_lost=b,critical_p95=c,ordinary_p95=d)
              for p,a,b,c,d in (("a",1,2,2,2),("b",1,3,2,2),("c",0,3,3,3))]
        self.assertEqual([r["pareto"] for r in pareto(rows)],[True,False,True])


class TwinTests(unittest.TestCase):
    def test_all_advisory_states_leave_control_frame_unchanged(self):
        frame={"after":"FIRE","output":{"fan":False,"pump":True,"buzzer":True},
               "timer":{"pumpStartedAt":100},"guard":{"canReset":False}}
        self.assertEqual(invariant_checks([frame]),4)
        self.assertTrue(frame["output"]["pump"])


if __name__=="__main__":
    unittest.main()
