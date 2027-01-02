import copy
import unittest
from advisory import check


def fixture():
    source = "a"*64
    base = lambda digest: dict(receipt_sha256=digest*64, source_sha256=source, verified=True)
    atoms = ["12.5", "don't", "keep", "keep"]
    spoken = ["twelve", "point", "five", "don’t", "keep", "keep"]
    mapping = [
        dict(atom_index=0, display_atom="12.5", spoken_tokens=spoken[:3], spoken_range=[0,3]),
        dict(atom_index=1, display_atom="don’t", spoken_tokens=["don't"], spoken_range=[3,4]),
        dict(atom_index=2, display_atom="keep", spoken_tokens=["keep"], spoken_range=[4,5]),
        dict(atom_index=3, display_atom="keep", spoken_tokens=["keep"], spoken_range=[5,6])]
    path = [dict(index=i, token=token, sample_span=[100+i*2000, 1500+i*2000],
                 origin="RAW_OBSERVED", support="SUPPORTED",
                 confidence="INDEPENDENTLY_CALIBRATED_SUPPORTED") for i,token in enumerate(spoken)]
    return dict(source_sha256=source, source_rate_hz=48000, source_samples=48000,
                caption_contract=dict(**base("b"), atoms=atoms),
                author_ledger=dict(**base("c"), caption_contract_sha256="b"*64, atoms=mapping),
                independent_transcript=dict(**base("d"), independent_of_author_expansion=True,
                                            tokens=spoken),
                raw_observed_path=dict(**base("e"), source_sample_clock_verified=True,
                    independent_transcript_sha256="d"*64, rate_hz=48000, source_samples=48000, tokens=path))


class LedgerTests(unittest.TestCase):
    def hold(self, fn, reason):
        r=fixture(); fn(r); out=check(r)
        self.assertEqual((out["status"],out["reason"]),("HOLD",reason))
        self.assertFalse(out["production_approval"])
    def test_decimal_contraction_repeat(self):
        r=fixture(); before=copy.deepcopy(r); out=check(r)
        self.assertEqual(r,before)
        self.assertEqual(out["status"],"ADVISORY_LEDGER_CONSISTENT")
        self.assertFalse(out["production_approval"])
        self.assertEqual(out["atoms"][0]["enclosing_source_samples"],[100,5500])
        self.assertEqual(out["atoms"][0]["display_atom"],"12.5")
        self.assertEqual(out["atoms"][1]["author_display_atom"],"don’t")
        self.assertEqual(out["atoms"][1]["display_atom"],"don't")
        self.assertEqual(out["atoms"][1]["observed_spoken_tokens"],["don’t"])
        self.assertEqual(out["atoms"][2]["spoken_range"],[4,5])
        self.assertEqual(out["atoms"][3]["spoken_range"],[5,6])
    def test_missing_ledger(self):
        self.hold(lambda r:r.pop("author_ledger"),"E_SCHEMA")
    def test_stale_source(self):
        self.hold(lambda r:r["author_ledger"].update(source_sha256="f"*64),"E_STALE_OR_UNVERIFIED")
    def test_stale_caption_reference(self):
        self.hold(lambda r:r["author_ledger"].update(caption_contract_sha256="f"*64),"E_STALE_REFERENCE")
    def test_stale_transcript_reference(self):
        self.hold(lambda r:r["raw_observed_path"].update(independent_transcript_sha256="f"*64),"E_STALE_REFERENCE")
    def test_unknown_author(self):
        self.hold(lambda r:r["author_ledger"].update(verified=False),"E_STALE_OR_UNVERIFIED")
    def test_shared_receipt(self):
        self.hold(lambda r:r["raw_observed_path"].update(receipt_sha256="d"*64),"E_RECEIPT_INDEPENDENCE")
    def test_transcript_not_independent(self):
        self.hold(lambda r:r["independent_transcript"].update(independent_of_author_expansion=False),"E_TRANSCRIPT_INDEPENDENCE")
    def test_clock_conflict(self):
        self.hold(lambda r:r["raw_observed_path"].update(rate_hz=16000),"E_OBSERVED_CLOCK")
    def test_decimal_display_split(self):
        self.hold(lambda r:r["caption_contract"]["atoms"].__setitem__(0,"12"),"E_DISPLAY_ATOM")
    def test_decimal_expansion_wrong(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][0]["spoken_tokens"].__setitem__(1,"dot"),"E_SPOKEN_IDENTITY")
    def test_decimal_expansion_missing(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][0]["spoken_tokens"].pop(),"E_RANGE_COVERAGE")
    def test_contraction_not_deleted_apostrophe(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][1]["spoken_tokens"].__setitem__(0,"dont"),"E_SPOKEN_IDENTITY")
    def test_curly_left_not_folded(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][1]["spoken_tokens"].__setitem__(0,"don‘t"),"E_SPOKEN_IDENTITY")
    def test_no_case_folding(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][2]["spoken_tokens"].__setitem__(0,"Keep"),"E_SPOKEN_IDENTITY")
    def test_reordered_repeat(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][2].update(spoken_range=[5,6]),"E_RANGE_COVERAGE")
    def test_overlap_indices(self):
        self.hold(lambda r:r["author_ledger"]["atoms"][1].update(spoken_range=[2,3]),"E_RANGE_COVERAGE")
    def test_missing_final_coverage(self):
        def mutate(r):
            r["caption_contract"]["atoms"].pop()
            r["author_ledger"]["atoms"].pop()
        self.hold(mutate,"E_RANGE_COVERAGE")
    def test_extra_observed_token(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"].append(copy.deepcopy(r["raw_observed_path"]["tokens"][0])),"E_COUNT")
    def test_observed_repeat_index_stale(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][5].update(index=4),"E_OBSERVED_ORDER")
    def test_raw_token_conflict(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][2].update(token="six"),"E_OBSERVED_ORDER")
    def test_zero(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][0].update(sample_span=[100,100]),"E_SPAN")
    def test_overlap(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][1].update(sample_span=[1499,3500]),"E_SPAN")
    def test_outside(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][5].update(sample_span=[10100,49000]),"E_SPAN")
    def test_interpolated(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][0].update(origin="INTERPOLATED"),"E_UNSUPPORTED_TIMING")
    def test_unsupported(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][0].update(support="UNKNOWN"),"E_UNSUPPORTED_TIMING")
    def test_unknown_confidence(self):
        self.hold(lambda r:r["raw_observed_path"]["tokens"][0].update(confidence="UNKNOWN"),"E_UNSUPPORTED_TIMING")
    def test_multiword_display_not_atom(self):
        def mutate(r):
            r["caption_contract"]["atoms"][0]="twelve point five"
            r["author_ledger"]["atoms"][0]["display_atom"]="twelve point five"
        self.hold(mutate,"E_DISPLAY_ATOM")

if __name__ == "__main__":
    unittest.main()
