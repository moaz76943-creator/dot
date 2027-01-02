import unittest,copy
from recipe import validate,ROLES
def a(state,x=540,y=700,width=500,axis=0):return dict(subject="demo-pad",state=state,x=x,y=y,width=width,axis_deg=axis)
def fixture():
    # Synthetic abstract pad states; no empirical claim or external asset.
    ends=[60,180,360,540,840];states=["unloaded","compressed","released","reveal","resting","stored"]
    shots=[]
    for i,e in enumerate(ends):
        b=ends[i-1] if i else 0
        shots.append(dict(id=f"shot-{i}",role=ROLES[i],start=b,end=e,entry=a(states[i]),exit=a(states[i+1]),event_start=b+1,event_payoff=b+min(30,e-b),edge_to_next="match_state" if i in (0,3) else ("end" if i==4 else "deliberate_cutaway")))
    return dict(fps=30,frames=840,shots=shots)
def multi(counts):
    p=fixture();out=[]
    for beat,n in zip(p["shots"],counts):
        span=beat["end"]-beat["start"]
        edges=[beat["start"]+span*i//n for i in range(n+1)]
        for j in range(n):
            sub=copy.deepcopy(beat);sub["id"]=f'{beat["id"]}-{j}';sub["start"]=edges[j];sub["end"]=edges[j+1]
            if j==0:
                sub["event_start"]=edges[j]+1;sub["event_payoff"]=min(edges[j]+30,edges[j+1])
            else:
                sub["entry"]=copy.deepcopy(beat["exit"]);sub["event_start"]=None;sub["event_payoff"]=None
            sub["edge_to_next"]="match_state" if j<n-1 else beat["edge_to_next"]
            out.append(sub)
    p["shots"]=out
    return p
class Tests(unittest.TestCase):
    def test_two_matches_not_approval(self):
        r=validate(fixture());self.assertEqual(r["status"],"DECLARED_RECIPE_MATCH_CONTRACT_ONLY");self.assertEqual(len(r["match_edges"]),2);self.assertFalse(r["production_ready"])
    def test_wide_or_missing_anchor(self):
        p=fixture();p["shots"][0]["entry"]["width"]=900;p["shots"][0]["entry"]["x"]=100
        with self.assertRaises(ValueError):validate(p)
    def test_subject_or_state_jump(self):
        for field,val in [("subject","other"),("state","wrong")]:
            p=fixture();p["shots"][1]["entry"][field]=val
            if field=="subject":p["shots"][1]["exit"][field]=val
            with self.assertRaises(ValueError):validate(p)
    def test_match_bounds(self):
        for field,val in [("x",610),("width",650),("axis_deg",25)]:
            p=fixture();p["shots"][1]["entry"][field]=val
            with self.assertRaises(ValueError):validate(p)
    def test_late_hook(self):
        p=fixture();p["shots"][0]["event_start"]=16
        with self.assertRaises(ValueError):validate(p)
    def test_frame_gap_and_unmatched_result(self):
        p=fixture();p["shots"][2]["start"]+=1
        with self.assertRaises(ValueError):validate(p)
        p=fixture();p["shots"][3]["edge_to_next"]="deliberate_cutaway"
        with self.assertRaises(ValueError):validate(p)
    def test_no_state_change_or_fake_integer(self):
        p=fixture();p["shots"][2]["exit"]["state"]=p["shots"][2]["entry"]["state"]
        with self.assertRaises(ValueError):validate(p)
        p=fixture();p["shots"][0]["event_start"]=True
        with self.assertRaises(ValueError):validate(p)
    def test_angle_wrap(self):
        p=fixture();p["shots"][0]["exit"]["axis_deg"]=179;p["shots"][1]["entry"]["axis_deg"]=-179
        self.assertEqual(validate(p)["match_edges"][0]["axis_delta_deg"],2)
    def test_eight_ten_twelve_subshots(self):
        for counts in ([1,2,2,2,1],[2,2,2,2,2],[2,3,3,2,2]):
            r=validate(multi(counts))
            self.assertEqual(r["subshots"],sum(counts));self.assertEqual(list(r["beats"].values()),counts)
    def test_missing_and_out_of_order_beat(self):
        p=multi([2,2,2,2,2]);p["shots"][2]["role"]=ROLES[2]
        with self.assertRaises(ValueError):validate(p)
        p=fixture();p["shots"][2]["role"]=ROLES[3]
        with self.assertRaises(ValueError):validate(p)
    def test_too_many_subshots_or_missing_action(self):
        p=multi([1,4,1,1,1])
        with self.assertRaises(ValueError):validate(p)
        p=multi([1,2,2,2,1]);s=p["shots"][1];s["event_start"]=None;s["event_payoff"]=None;s["entry"]=copy.deepcopy(s["exit"])
        with self.assertRaises(ValueError):validate(p)
    def test_partial_event_and_unexplained_change(self):
        p=multi([1,2,2,2,1]);p["shots"][2]["event_start"]=p["shots"][2]["start"]
        with self.assertRaises(ValueError):validate(p)
        p=multi([1,2,2,2,1]);p["shots"][2]["exit"]["state"]="unexplained"
        with self.assertRaises(ValueError):validate(p)
if __name__=="__main__":unittest.main()
