import unittest
import numpy as np
from advisory import assess

H,W=128,128
HERO=[46,18,119,108]
BG=[3,7,43,118]
CAP=[[45,112,123,127]]
T=[0,150,300,450]
rng=np.random.default_rng(18)
# Smooth bright/dark textured regions with independent deterministic noise.
BGBASE=rng.integers(30,200,(H,W),dtype=np.uint8)
OBJECT=rng.integers(30,230,(60,58),dtype=np.uint8)

def scene(x=54,y=24):
    f=BGBASE.copy()
    # Quiet hero field surrounding textured object.
    f[18:108,46:119]=90
    f[y:y+60,x:x+58]=OBJECT
    return f

def shot(frames,t=T,hero=HERO,bg=BG,cap=CAP):
    return assess(frames,t,hero,bg,cap,same_shot_verified=True,source_frames_verified=True)

def shift(frame,dx,dy):
    return np.roll(frame,(dy,dx),(0,1))

def zoom(frame,scale):
    yy,xx=np.indices(frame.shape)
    yy=np.clip(np.rint((yy-(H-1)/2)/scale+(H-1)/2),0,H-1).astype(int)
    xx=np.clip(np.rint((xx-(W-1)/2)/scale+(W-1)/2),0,W-1).astype(int)
    return frame[yy,xx]

class MotionTests(unittest.TestCase):
    def test_static(self):
        result=shot([scene()]*4)
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(result["reason"],"LOCAL_MOTION_INSUFFICIENT")
    def test_pan_only(self):
        result=shot([shift(scene(),i*2,0) for i in range(4)])
        self.assertEqual(result["status"],"HOLD")
        self.assertNotEqual(result.get("active_time_share"),1)
    def test_zoom_only(self):
        result=shot([zoom(scene(),1+i*.018) for i in range(4)])
        self.assertEqual(result["status"],"HOLD")
    def test_local_translation(self):
        result=shot([scene(x=52+i*3) for i in range(4)])
        self.assertEqual(result["status"],"ADVISORY_LOCAL_TRACK_MOTION",result)
        self.assertFalse(result["production_approval"])
        self.assertTrue(result["semantic_review_required"])
        self.assertEqual(result["active_time_share"],1)
    def test_local_with_camera_pan(self):
        result=shot([shift(scene(x=52+i*3),i,0) for i in range(4)])
        self.assertEqual(result["status"],"ADVISORY_LOCAL_TRACK_MOTION",result)
    def test_aliased_rotation_uncertainty_holds(self):
        frames=[]
        yy,xx=np.indices(OBJECT.shape)
        cy,cx=(OBJECT.shape[0]-1)/2,(OBJECT.shape[1]-1)/2
        for i in range(4):
            angle=np.deg2rad(i*6)
            sy=np.rint((yy-cy)*np.cos(angle)+(xx-cx)*np.sin(angle)+cy).astype(int)
            sx=np.rint(-(yy-cy)*np.sin(angle)+(xx-cx)*np.cos(angle)+cx).astype(int)
            valid=(sy>=0)&(sy<OBJECT.shape[0])&(sx>=0)&(sx<OBJECT.shape[1])
            rotated=np.full(OBJECT.shape,90,dtype=np.uint8)
            texture=((OBJECT.astype(float)+np.roll(OBJECT,1,axis=0)+np.roll(OBJECT,1,axis=1)+np.roll(np.roll(OBJECT,1,axis=0),1,axis=1))/4).astype(np.uint8)
            rotated[valid]=texture[sy[valid],sx[valid]]
            f=scene(); f[24:84,54:112]=rotated; frames.append(f)
        result=shot(frames)
        self.assertEqual(result["status"],"HOLD",result)
        self.assertEqual(result["reason"],"INSUFFICIENT_TRACKING_OR_DISCONTINUITY")
        self.assertTrue(result["diagnostics"][0]["active"])
    def test_caption_inside_hero_excluded(self):
        frames=[]
        for i in range(4):
            f=scene(); f[18:34,46:119]=rng.integers(0,255,(16,73),dtype=np.uint8)
            frames.append(f)
        result=shot(frames,cap=[[46,18,119,34]])
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(result["reason"],"LOCAL_MOTION_INSUFFICIENT")
    def test_global_lighting(self):
        result=shot([np.clip(scene().astype(int)+i*12,0,255).astype(np.uint8) for i in range(4)])
        self.assertEqual(result["status"],"HOLD")
    def test_cut(self):
        result=shot([scene(),scene(),rng.integers(0,255,(H,W),dtype=np.uint8),scene()])
        self.assertEqual(result["status"],"HOLD")
    def test_caption_only(self):
        f=[]
        for i in range(4):
            img=scene(); img[112:127,45:123]=rng.integers(0,255,(15,78),dtype=np.uint8)
            f.append(img)
        self.assertEqual(shot(f)["reason"],"LOCAL_MOTION_INSUFFICIENT")
    def test_partial_occlusion(self):
        frames=[scene(),scene(),scene(),scene()]
        frames[2][18:108,46:119]=90
        self.assertEqual(shot(frames)["status"],"HOLD")
    def test_textureless(self):
        self.assertEqual(shot([np.zeros((H,W),dtype=np.uint8)]*4)["reason"],
                         "INSUFFICIENT_TRACKING_OR_DISCONTINUITY")
    def test_inactive_gap(self):
        frames=[scene(x=52),scene(x=55),scene(x=58),scene(x=58),scene(x=58),scene(x=58)]
        result=shot(frames,[0,150,300,450,600,750])
        self.assertEqual(result["status"],"HOLD")
        self.assertGreaterEqual(result["longest_inactive_gap_ms"],450)
    def test_missing_attestation(self):
        self.assertEqual(assess([scene()]*4,T,HERO,BG,CAP)["reason"],
                         "MISSING_SOURCE_OR_SHOT_ATTESTATION")
    def test_overlap_roi(self):
        self.assertEqual(shot([scene()]*4,bg=HERO)["reason"],"ROI")
    def test_bad_clock(self):
        self.assertEqual(shot([scene()]*4,[0,150,150,450])["reason"],"CLOCK_CADENCE")
    def test_bad_dtype(self):
        self.assertEqual(shot([scene().astype(float)]*4)["reason"],"FRAME_FORMAT")

if __name__=="__main__":
    unittest.main()
