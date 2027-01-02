import copy
import unittest
from advisory import check


def fixture():
    # Invented sample clocks and labels, no actual speech.
    tokens = ["keep", "keep", "12.5"]
    symbols = [["k", "ee", "p"], ["k", "ee", "p"], ["twelve", "point", "five"]]
    r = dict(source_sha256="a"*64, analysis_sha256="b"*64,
             mapping_receipt_sha256="c"*64, raw_path_sha256="d"*64,
             transcript_receipt_sha256="e"*64, annotation_receipt_sha256="f"*64,
             calibration_receipt_sha256="1"*64, score_threshold=70, score_direction="HIGHER", source_rate_hz=48000,
             source_samples=96000, analysis_rate_hz=16000, analysis_samples=24000,
             analysis_start_source_sample=4800, independent_transcript=tokens[:],
             attestations={key: True for key in (
                "source_mapping_verified", "independent_transcript_verified",
                "independent_annotation_verified", "raw_path_verified",
                "known_transcript_not_used_for_independent_check",
                "positive_negative_calibration_verified")}, words=[], path=[])
    for i, (token, phones) in enumerate(zip(tokens, symbols)):
        start = 2000 + i * 5000
        r["words"].append(dict(token=token, symbols=phones[:],
            annotation_start=[4800+3*start, 4800+3*start+20],
            annotation_end=[4800+3*(start+3000)-20,4800+3*(start+3000)],
            annotation_state="INDEPENDENT_SUPPORTED"))
        r["path"].append(dict(word_index=i, token=token,
            negative_evidence="NO_OMISSION_INSERTION_CONFUSABLE_OR_NOISE",
            symbols=[dict(symbol=p, analysis_span=[start+j*1000, start+(j+1)*1000],
                origin="RAW_ACOUSTIC_PATH", support="SUPPORTED",
                calibration_state="ABOVE_CALIBRATED_SUPPORT", support_score=90) for j,p in enumerate(phones)]))
    return r


class AdvisoryTests(unittest.TestCase):
    def hold(self, mutate, reason):
        r = fixture()
        mutate(r)
        out = check(r)
        self.assertEqual(out["status"], "HOLD")
        self.assertEqual(out["reason"], reason)
        self.assertFalse(out["production_approval"])

    def test_valid_repeat_and_decimal(self):
        out = check(fixture())
        self.assertEqual(out["status"], "ADVISORY_EVIDENCE_CONSISTENT")
        self.assertEqual(out["words_checked"], 3)
        self.assertEqual(out["diagnostics"][2]["outside_annotation_ms"], [0, 0])
        self.assertFalse(out["production_approval"])

    def test_missing(self):
        self.hold(lambda r:r.pop("source_sha256"), "E_SCHEMA")
    def test_bad_digest(self):
        self.hold(lambda r:r.update(source_sha256="UNKNOWN"), "E_MISSING_DIGEST")
    def test_independence(self):
        self.hold(lambda r:r.update(annotation_receipt_sha256=r["raw_path_sha256"]), "E_INDEPENDENCE")
    def test_unknown_calibration(self):
        self.hold(lambda r:r["attestations"].update(positive_negative_calibration_verified=False), "E_PROVENANCE")
    def test_omitted_word(self):
        self.hold(lambda r:r["independent_transcript"].pop(1), "E_WORD_COUNT")
    def test_inserted_word(self):
        self.hold(lambda r:r["path"].append(copy.deepcopy(r["path"][1])), "E_WORD_COUNT")
    def test_confusable(self):
        self.hold(lambda r:r["independent_transcript"].__setitem__(0,"key"), "E_TRANSCRIPT")
    def test_noise(self):
        self.hold(lambda r:r["path"][0].update(negative_evidence="NOISE"), "E_NEGATIVE_EVIDENCE")
    def test_zero_span(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(analysis_span=[2000,2000]), "E_SPAN_ORDER_OR_LENGTH")
    def test_overlap(self):
        self.hold(lambda r:r["path"][0]["symbols"][1].update(analysis_span=[2999,4000]), "E_SPAN_ORDER_OR_LENGTH")
    def test_unknown_confidence(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(calibration_state="UNKNOWN"), "E_UNSUPPORTED_SYMBOL")
    def test_below_calibrated_score(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(support_score=69), "E_SCORE_BELOW_CALIBRATION")
    def test_missing_numeric_score(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(support_score=None), "E_SCORE_BELOW_CALIBRATION")
    def test_lower_direction(self):
        r=fixture()
        r.update(score_direction="LOWER", score_threshold=90)
        self.assertEqual(check(r)["status"], "ADVISORY_EVIDENCE_CONSISTENT")
    def test_interpolated(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(origin="INTERPOLATED"), "E_UNSUPPORTED_SYMBOL")
    def test_unsupported(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(support="NONE"), "E_UNSUPPORTED_SYMBOL")
    def test_bad_repeat_index(self):
        self.hold(lambda r:r["path"][1].update(word_index=0), "E_PATH_ORDER")
    def test_wrong_symbol(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(symbol="g"), "E_SYMBOL_MISMATCH")
    def test_bad_span(self):
        self.hold(lambda r:r["path"][0]["symbols"][0].update(analysis_span=[-1,2000]), "E_SPAN_ORDER_OR_LENGTH")
    def test_bad_clock(self):
        self.hold(lambda r:r.update(analysis_start_source_sample=48000), "E_ANALYSIS_OUTSIDE_SOURCE")
    def test_boundary_disagreement(self):
        self.hold(lambda r:r["words"][0].update(annotation_start=[0,1]), "E_BOUNDARY_DISAGREEMENT")
    def test_wide_uncertainty(self):
        self.hold(lambda r:r["words"][0].update(annotation_start=[1000,11000]), "E_ANNOTATION_UNCERTAINTY")
    def test_unverified_annotation(self):
        self.hold(lambda r:r["words"][0].update(annotation_state="AMBIGUOUS"), "E_ANNOTATION_UNSUPPORTED")
    def test_decimal_split(self):
        self.hold(lambda r:r["independent_transcript"].__setitem__(2,"12"), "E_TRANSCRIPT")

if __name__ == "__main__":
    unittest.main()
