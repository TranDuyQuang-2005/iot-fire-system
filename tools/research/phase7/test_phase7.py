import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

from audit import NODES, majority
from benchmark import metric, timing
from features import CHANNELS, Record, assert_no_footprint_overlap, grid, prepare_trial, variant_packets


class Phase7Tests(unittest.TestCase):
    def test_node_majority_cannot_promote_one_early_label(self):
        t=pd.Timestamp("2022-01-01T00:00:00Z")
        labels=pd.DataFrame({"ts":[t]*9,"flag":["Fire"]+["NoFire"]*8})
        self.assertEqual(majority(labels,"flag").iloc[0],"NoFire")

    def test_right_closed_receipt_bins(self):
        t=pd.Timestamp("2022-01-01T00:00:00Z")
        frame=pd.DataFrame({"ts":[t+pd.Timedelta(seconds=s) for s in (9,10,10.1)],"node":["0008"]*3,
                            **{ch:[1.,2.,3.] for ch in CHANNELS}})
        binned=grid(frame)
        self.assertEqual(binned.loc[(t+pd.Timedelta(seconds=10),"0008"),CHANNELS[0]],2.)
        self.assertEqual(binned.loc[(t+pd.Timedelta(seconds=20),"0008"),CHANNELS[0]],3.)

    def test_incident_time_footprints_cannot_overlap(self):
        a={"id":"one","start_utc":"2022-01-01T00:01:00Z","reference_utc":"2022-01-01T00:01:00Z",
           "end_utc":"2022-01-01T00:20:00Z"}
        b={**a,"id":"two","start_utc":"2022-01-01T00:06:00Z","reference_utc":"2022-01-01T00:07:00Z"}
        with self.assertRaisesRegex(ValueError,"share raw timestamps"):
            assert_no_footprint_overlap([a,b])

    def test_late_duplicate_keeps_first_arrival(self):
        t=pd.Timestamp("2022-01-01T00:05:00Z")
        clock=pd.date_range(t-pd.Timedelta(seconds=180),t+pd.Timedelta(seconds=300),freq="10s")
        values=np.ones((len(clock),len(NODES),len(CHANNELS)))
        duplicate=variant_packets(values,clock,t,"duplicates")
        baseline=variant_packets(values,clock,t,"clean")
        self.assertTrue(np.array_equal(duplicate[1],baseline[1]))

    def test_future_packet_does_not_reach_primary_features(self):
        t=pd.Timestamp("2022-01-01T00:05:00Z")
        clock=pd.date_range(t-pd.Timedelta(seconds=180),t+pd.Timedelta(seconds=300),freq="10s")
        ix=pd.MultiIndex.from_product([clock,NODES],names=["ts","node"])
        x=pd.DataFrame(np.ones((len(ix),len(CHANNELS))),index=ix,columns=CHANNELS)
        label=pd.DataFrame({"ts":ix.get_level_values(0),"fire_label":"NoFire","progress_label":"Outgasing"})
        trial={"id":"N1","condition":"nuisance","start_utc":str(t),"end_utc":str(clock[-1]),"reference_utc":str(t)}
        start,_=prepare_trial(x,label,trial,"clean")
        x.loc[(t+pd.Timedelta(seconds=130),slice(None)),:]=1000
        perturbed,_=prepare_trial(x,label,trial,"clean")
        a=next(r for r in start if r.primary)
        b=next(r for r in perturbed if r.primary)
        self.assertTrue(np.array_equal(a.values,b.values,equal_nan=True))

    def test_unknown_not_counted_as_true_negative(self):
        abstain=np.array([np.nan,np.nan])
        r=metric([1,0],abstain,abstain,.5)
        self.assertEqual((r["coverage"],r["tn_scored"],r["unknown_negative"],r["unknown_positive"]),(0.,0,1,1))
        self.assertEqual(r["fnr_including_abstain"],1.)
        self.assertIsNone(r["pr_auc_scored"])

    def test_timing_needs_two_scored_active_ticks_after_reference(self):
        r=Record("S1",0,1,False,False,"curated_active",np.ones((10,5)),np.ones(10),np.ones(10))
        rows=[replace(r,tick=t) for t in (0,10,20,30)]
        item={"id":"S1","condition":"fire","reference_utc":"2022-01-01T00:01:00Z","flaming_marker_utc":None}
        result=timing(rows,item,np.array([.9,np.nan,.8,.85]),.5)
        self.assertEqual(result["first_confirmed_active_after_reference_s"],30)
        self.assertIsNone(result["descriptive_margin_to_curated_flaming_s"])


if __name__=="__main__":
    unittest.main()
