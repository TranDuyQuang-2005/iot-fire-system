"""Regression checks on causal replay, abstention and finite independent queues."""

import unittest

import numpy as np

from en54 import Run, SENSORS, deduplicate, observation_grid
from evaluate import summarize
from hybrid_phase4 import Sample, decide, inject, snapshot
from transport import Pending, Record, choose, simulate


class DataTests(unittest.TestCase):
    def test_clock_reset_cannot_put_future_segment_in_first_window(self):
        run=Run("A","Large Scale 1","fit",1,np.array([0.,1.,1.,2.,0.,1.,2.,3.]),
                np.tile(np.arange(8).reshape(-1,1),(1,len(SENSORS))),"x","1","Seconds")
        grid=observation_grid(run)
        np.testing.assert_array_equal(grid[:3,0],[0,1,3])
        self.assertTrue(np.isnan(grid[3]).all())

    def test_duplicated_prefix_stays_within_a_partition(self):
        signal=np.tile(np.arange(121).reshape(-1,1),(1,len(SENSORS)))
        a=Run("A","Large Scale 1","fit",1,np.arange(121),signal,"x","1","Seconds")
        b=Run("B","Large Scale 2","validation",1,np.arange(121),signal,"x","1","Seconds")
        retained, audit=deduplicate([a,b])
        self.assertEqual([r.identifier for r in retained],["A"])
        self.assertEqual(audit[1]["status"],"DUPLICATE_WITHIN_COHORT")

    def test_late_data_and_synthetic_rails_are_excluded(self):
        sequence=[Sample(i,i,i,np.full(len(SENSORS),1+i/20)) for i in range(121)]
        delayed=Sample(121,117,123,np.full(len(SENSORS),50.))
        np.testing.assert_array_equal(snapshot(sequence,120,True).features,
                                      snapshot(sequence+[delayed],120,True).features)
        clean=snapshot(sequence,120,True)
        saturated=snapshot(inject(sequence,"adc_saturation"),120,True)
        self.assertGreater(clean.reliability[0],0)
        self.assertEqual(saturated.reliability[0],0)
        self.assertGreater(saturated.reliability[2],0)

    def test_unknown_is_explicit_and_positive_abstentions_are_counted(self):
        self.assertEqual(decide(None,.5),"UNKNOWN")
        report=summarize([{"label":1,"decision":"UNKNOWN","score":None},
                          {"label":0,"decision":"NO_ALERT","score":.1}])
        self.assertEqual((report["fn"],report["unknown_fire"],report["coverage"]),(1,1,.5))
        self.assertEqual(report["accepted_fn"],0)


class TransportTests(unittest.TestCase):
    def test_priority_yields_to_a_ready_ordinary_record(self):
        entries={1:Pending(Record("A",1,0,True),0),2:Pending(Record("A",2,0,False),0)}
        self.assertTrue(choose(entries,3,True,2).record.critical)
        self.assertFalse(choose(entries,3,True,3).record.critical)

    def test_priority_reserves_space_with_matched_capacity(self):
        records=[Record("A",seq,seq,seq in (8,9)) for seq in range(15)]
        fifo=simulate(records,"durable_fifo",4,(0,12))
        reserved=simulate(records,"adaptive_reserved",4,(0,12))
        self.assertLess(reserved.metrics["critical_lost"],fifo.metrics["critical_lost"])
        self.assertLessEqual(reserved.metrics["peak_slots"],4)
        self.assertEqual(reserved.metrics["ack"],reserved.metrics["committed"])

    def test_lost_ack_retries_do_not_duplicate_commit_and_runs_match(self):
        records=[Record("A",i,i,False) for i in range(33)]
        a=simulate(records,"durable_fifo",32,(3,15))
        b=simulate(records,"durable_fifo",32,(3,15))
        self.assertEqual(a.metrics,b.metrics)
        self.assertGreater(a.metrics["duplicates_blocked"],0)
        self.assertEqual(a.metrics["duplicate_commits"],0)
        self.assertEqual(a.metrics["ack"],33)
