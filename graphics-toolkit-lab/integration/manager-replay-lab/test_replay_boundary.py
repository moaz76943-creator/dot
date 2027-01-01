"""Portable synthetic state tests. Never read or regenerate the golden MP4.

The observed descriptor is a mock, not fresh artifact proof. The real replay
suite and its measured evidence remain separate historical receipts.
"""
import unittest
from unittest.mock import patch
import replay as module
from handoff import Held


class PortableReplayBoundary(unittest.TestCase):
    def setUp(self):
        self.actual = {"sha256": module.GOLDEN_SHA, "git_blob": module.GOLDEN_BLOB,
                       "bytes": module.GOLDEN_BYTES}
        self.artifacts = [{"id": "oven-native-60", "bytes": module.GOLDEN_BYTES,
                           "sha256": module.GOLDEN_SHA}]
        self.metadata_reads = []
        original_read = module.read_fixed

        def fixed_metadata_only(root, relative, max_bytes):
            self.assertEqual(root, module.LAB)
            self.assertIn(relative, module.PINS)
            self.assertTrue(relative.endswith('.json'))
            self.assertEqual(max_bytes, 1 << 20)
            self.metadata_reads.append(relative)
            return original_read(root, relative, max_bytes)

        self.read = patch.object(module, 'read_fixed', side_effect=fixed_metadata_only)
        self.obs = patch.object(module, 'observed_reference',
                                return_value=(self.artifacts, self.actual))
        self.read.start()
        self.observation = self.obs.start()
        self.addCleanup(self.read.stop)
        self.addCleanup(self.obs.stop)

    def held(self, result, reason):
        self.assertEqual(result['status'], 'HOLD')
        self.assertEqual(result['reason'], reason)
        self.assertFalse(result['publish'] or result['release_approved'] or result['launch_authorized'])

    def test_mock_reference_role_lease_absent(self):
        result = module.replay(requested_scope='reference')
        self.held(result, 'MISSING_AUTHENTICATED_ROLE_AND_LEDGER_EVIDENCE')
        self.assertEqual(result['handoff_events_created'], 0)
        self.assertEqual(result['new_render_calls'], 0)
        self.observation.assert_called_once_with()
        self.assertEqual(len(self.metadata_reads), 4)

    def test_mock_reference_not_full_candidate_qa(self):
        result = module.replay()
        self.held(result, 'REFERENCE_IS_NOT_FULL_CANDIDATE_QA')
        self.assertEqual(result['source_clean_checks'],
                         {'default': 53, 'native': 54, 'all_files_unchanged': True})

    def test_mock_stale_key_same_descriptor(self):
        self.assertNotEqual(module.OLD_KEY, module.CURRENT_KEY)
        result = module.replay(module.OLD_KEY)
        self.held(result, 'STALE_INPUT_KEY_DESPITE_IDENTICAL_OUTPUT')
        self.assertTrue(result['old_recipe_same_output'])

    def test_c011_metadata_only(self):
        result = module.replay()
        self.assertEqual(result['C011']['status'], 'HOLD_PRETEXT_REQUIRED')
        self.assertFalse(result['C011']['media_bytes_recomputed'])
        self.assertIn('integration/title-contrast-lab/evidence/c011-adjacent-proxy.json', self.metadata_reads)

    def test_missing_observation_fails_closed(self):
        self.observation.side_effect = Held('synthetic absent source')
        self.held(module.replay(), 'FIXED_INPUT_UNAVAILABLE_OR_IDENTITY_MISMATCH')
        self.assertEqual(self.metadata_reads, [])

    def test_bad_metadata_digest_fails_closed(self):
        with patch.object(module, 'read_fixed', return_value=b'{}'):
            self.held(module.replay(), 'FIXED_INPUT_UNAVAILABLE_OR_IDENTITY_MISMATCH')

    def test_invalid_request_never_observes_or_reads(self):
        self.held(module.replay(requested_scope='../publish'), 'FIXED_INPUT_UNAVAILABLE_OR_IDENTITY_MISMATCH')
        self.observation.assert_not_called()
        self.assertEqual(self.metadata_reads, [])


if __name__ == '__main__':
    unittest.main()
