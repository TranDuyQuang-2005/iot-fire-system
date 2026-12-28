import unittest

import numpy as np
import pandas as pd

from native import observation,stream
from robust import CHANNELS,NODES,MAX_AGE_TICKS,summary,faults,tolerance_gate
from integration import Event, simulate
from twin_isolation import annotate,signature


class ResearchBoundaries(unittest.TestCase):
    def test_future_delayed_and_skewed_frames_not_read(self):
        v=np.ones((3,1,1))
        time=np.array([[1],[2],[4]])
        offered=np.array([[0],[1],[2]])
        actual=np.array([[0],[4],[2]])
        got=tolerance_gate(v,time,actual,offered,2)
        self.assertTrue(np.isfinite(got[0]).all())
        self.assertTrue(np.isnan(got[1:]).all())

    def test_hard_stale_bound(self):
        shape=(len(NODES),len(CHANNELS))
        v=np.ones((13,*shape))
        a=np.broadcast_to(np.arange(12,-1,-1)[:,None],(13,len(NODES)))
        v[-MAX_AGE_TICKS:]=np.nan
        x,q,age,_,_=summary(v,np.ones((6,*shape)),a)
        self.assertTrue((q>0).all())
        self.assertTrue((age==MAX_AGE_TICKS*10).all())
        v[-MAX_AGE_TICKS-1:]=np.nan
        _,q,_,_,why=summary(v,np.ones((6,*shape)),a)
        self.assertTrue((q==0).all())
        self.assertGreater(why["stale"],0)

    def test_missing_channel_not_imputed(self):
        shape=(len(NODES),len(CHANNELS))
        v=np.ones((7,*shape))
        v[:,:,0]=np.nan
        who=np.zeros((7,len(NODES)))
        x,q,_,_,why=summary(v,np.ones((5,*shape)),who)
        self.assertTrue(np.isnan(x[0]).all())
        self.assertEqual(q[0],0)
        self.assertGreater(why["recent_support"],0)

    def test_duplicate_causal_slots_match(self):
        t=pd.Timestamp("2022-07-04T10:00:00Z")
        time=pd.date_range(t-pd.Timedelta(seconds=180),t+pd.Timedelta(seconds=300),freq="10s")
        x=np.ones((len(time),len(NODES),len(CHANNELS)))
        clean=faults(x,time,t,"clean","S1")
        dup=faults(x,time,t,"duplicates","S1")
        self.assertTrue(np.array_equal(clean[1],dup[1]))
        self.assertGreater(dup[-1],0)

    def test_unmarked_high_rail_is_not_fire_and_missing_abstains(self):
        base={"t":10.,"Temperature":26.,"Humidity":50.,"SmokeRaw":4095.,"FlameDetected":False,
              "DhtOk":True,"DhtQuality":"OK"}
        first=observation([],base)
        self.assertTrue(first["adc_at_high_rail"])
        self.assertFalse(first["gas_response"])
        unknown=observation([],base|{"SmokeRaw":np.nan,"Temperature":np.nan,"FlameDetected":None})
        self.assertEqual(unknown["advisory"],"UNKNOWN")

    def test_native_does_not_reuse_baseline_after_a_receipt_gap(self):
        base={"Temperature":26.,"Humidity":50.,"SmokeRaw":4095.,"FlameDetected":False,
              "DhtOk":True,"DhtQuality":"OK","session":"s"}
        values=[base|{"t":t} for t in (0.,10.,20.,30.)]+[base|{"t":100.,"SmokeRaw":152.}]
        r=list(stream(values))
        self.assertFalse(r[-1]["gas_evaluable"])
        self.assertEqual(r[-1]["advisory"],"UNKNOWN")

    def test_outbox_retries_preserve_commit_ack_bounds(self):
        events=[Event(i,i*10,False) for i in range(10)]
        delivered,stat=simulate(events,"durable_fifo",24,outage=(10,37),lost_ack=True)
        self.assertEqual(len(delivered),10)
        self.assertEqual(stat["duplicate_commits"],0)
        self.assertEqual(stat["ack"],10)
        self.assertGreater(stat["duplicates_blocked"],0)

    def test_advisory_sidecar_leaves_control_trace_identical(self):
        frame={"after":"FIRE","output":{"pump":True,"fan":False,"buzzer":True},
               "guard":{"canReset":False}}
        before=signature(frame)
        for answer in ("ALERT","NO_ALERT","UNKNOWN"):
            projected=annotate(frame,answer)
            self.assertEqual(signature(projected["control_trace"]),before)


if __name__=="__main__":
    unittest.main()
