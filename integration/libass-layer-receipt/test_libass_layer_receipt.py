import copy,hashlib,unittest
from libass_layer_receipt import compare,digest_sequence

def h(x):return hashlib.sha256(x.encode()).hexdigest()
def planes(label):
    return [dict(name=n,w=w,h=hgt,row_width_bytes=w,packed_bytes=w*hgt,sha256=h(label+n))
            for n,w,hgt in [("Y",360,640),("U",180,320),("V",180,320)]]
def node(order,t,x,y,w,hgt,stride,rgba):
    rows=[h("invented row "+str(i)+" "+str(order)) for i in range(hgt)] if w and hgt else []
    return dict(order=order,type=t,x=x,y=y,w=w,h=hgt,stride=stride,color_rgba=rgba,
                color_opacity=255-(rgba&255),skipped=not bool(w and hgt),
                row_width_bytes=w if w and hgt else 0,packed_row_bytes=w*hgt,row_sha256=rows,
                ordered_rows_sha256=digest_sequence(rows))
def fixture():
    common=dict(frame=12,pts=12,time_base=[1,30],timestamp_ms=400,width=360,height=640,pix_fmt="yuv420p",
                library_api=0x01703000,libass_sha256=h("lib"),track_sha256=h("track"),
                settings_sha256=h("settings"),font_sha256=[h("font")],pre_planes=planes("pre"),post_planes=planes("post"))
    trace=copy.deepcopy(common);stock=copy.deepcopy(common)
    trace.update(same_call=True,trace_runner_sha256=h("trace runner"),
                 nodes=[node(0,"SHADOW",40,50,20,16,32,0x11223377),
                        node(1,"OUTLINE",38,48,22,18,32,0x00000000),
                        node(2,"CHARACTER",40,50,19,14,32,0xffffff00)])
    stock.update(untouched_stock=True,stock_runner_sha256=h("stock runner"))
    return trace,stock
def got(x):
    return compare(*x,verified_same_call=True,verified_untouched_stock=True)
class Tests(unittest.TestCase):
    def test_exact_mixed_overlap(self):
        r=got(fixture());self.assertEqual(r["status"],"EXACT_NATIVE_LAYER_RECEIPT_MATCH_ADVISORY_ONLY")
        self.assertEqual(r["partial_color_opacity_nodes"],1);self.assertEqual(r["cross_type_bbox_overlap_pairs"],3)
        self.assertFalse(r["exclusive_mask_proven"]);self.assertFalse(r["production_ready"]);self.assertFalse(r["overrides_actual_gate"])
    def test_strict_attestations(self):
        self.assertEqual(compare(*fixture())["status"],"HOLD_LAYER_RECEIPT")
        self.assertEqual(compare(*fixture(),verified_same_call=1,verified_untouched_stock=True)["status"],"HOLD_LAYER_RECEIPT")
    def test_missing_original(self):
        self.assertEqual(got((None,fixture()[1]))["status"],"HOLD_LAYER_RECEIPT")
    def test_missing_stock(self):
        self.assertEqual(got((fixture()[0],None))["status"],"HOLD_LAYER_RECEIPT")
    def test_wrong_source_call(self):
        x=fixture();x[0]["same_call"]=False
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_wrong_font_settings_track(self):
        for k,v in [("font_sha256",[h("different")]),("settings_sha256",h("different")),("track_sha256",h("different"))]:
            x=fixture();x[0][k]=v;self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_wrong_timestamp(self):
        x=fixture();x[0]["timestamp_ms"]=399;x[1]["timestamp_ms"]=399
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_wrong_node_order(self):
        x=fixture();x[0]["nodes"].reverse()
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_invalid_node_type(self):
        x=fixture();x[0]["nodes"][0]["type"]="OTHER"
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_stride_padding_forbidden(self):
        x=fixture();q=x[0]["nodes"][0];q["row_width_bytes"]=q["stride"]
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_zero_dimensions_skipped(self):
        x=fixture();x[0]["nodes"].append(node(3,"OUTLINE",0,0,0,17,0,0))
        r=got(x);self.assertEqual(r["nonzero_geometry_nodes"],3)
        x[0]["nodes"][-1]["skipped"]=False;self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_zero_dimensions_no_bitmap_rows(self):
        x=fixture();q=node(3,"OUTLINE",0,0,17,0,0,0);q["row_sha256"]=[h("unexpected")];x[0]["nodes"].append(q)
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_row_digest_mismatch(self):
        x=fixture();x[0]["nodes"][0]["row_sha256"][0]=h("bad")
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_color_alpha_inverse(self):
        x=fixture();x[0]["nodes"][0]["color_opacity"]=119
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_node_clipping_bounds(self):
        x=fixture();x[0]["nodes"][0]["x"]=350
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_pre_post_plane_mismatch(self):
        for key in ("pre_planes","post_planes"):
            x=fixture();x[1][key][1]["sha256"]=h("bad")
            self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_plane_shape_mismatch(self):
        x=fixture();x[0]["pre_planes"][1]["w"]=360
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_missing_planes(self):
        x=fixture();del x[1]["post_planes"]
        self.assertEqual(got(x)["status"],"HOLD_LAYER_RECEIPT")
    def test_no_mutation(self):
        x=fixture();p=copy.deepcopy(x);got(x);self.assertEqual(x,p)
if __name__=="__main__":unittest.main()
