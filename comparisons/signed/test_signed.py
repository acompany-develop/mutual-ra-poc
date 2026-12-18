# SPDX-License-Identifier: MIT

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from runpy import run_path
from unittest.mock import Mock

from cryptography.exceptions import InvalidSignature

from comparisons.signed.prepare import prepare


class SignedReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name)
        prepare(self.output)
        self.records = json.loads((self.output / "references.json").read_bytes())
        self.node1 = run_path(str(self.output / "node1.py"))
        self.node2 = run_path(str(self.output / "node2.py"))

    def test_expected_pcr_extends_the_verified_peer_hash_once(self):
        for node, peer in ((self.node1, 2), (self.node2, 1)):
            with self.subTest(peer=peer):
                source = (self.output / f"node{peer}.py").read_bytes()
                ref = node["verify_reference"](self.records[f"__NODE{peer}"])
                digest = hashlib.sha256(source).digest()
                self.assertEqual(ref, digest.hex())
                expected = hashlib.sha256(bytes(32) + digest).digest()
                self.assertEqual(node["expected_pcr"](ref), expected)

    def test_rejects_tampering(self):
        for field in ("sha256", "signature"):
            with self.subTest(field=field):
                record = self.records["__NODE2"].copy()
                data = bytearray.fromhex(record[field])
                data[0] ^= 1
                record[field] = data.hex()
                with self.assertRaises(InvalidSignature):
                    self.node1["verify_reference"](record)

    def test_rejects_valid_signature_for_wrong_node(self):
        with self.assertRaises(InvalidSignature):
            self.node1["verify_reference"](self.records["__NODE1"])

    def test_rejects_valid_signature_from_another_build(self):
        other = self.output / "other"
        prepare(other)
        records = json.loads((other / "references.json").read_bytes())
        with self.assertRaises(InvalidSignature):
            self.node1["verify_reference"](records["__NODE2"])

    def test_nodes_only_read_the_preloaded_pcr(self):
        for index, node in enumerate((self.node1, self.node2), start=1):
            with self.subTest(node=index):
                source = (self.output / f"node{index}.py").read_text()
                self.assertNotRegex(
                    source, r"\b(?:pcr_reset|pcr_extend|open|read_bytes)\("
                )
                tpm = Mock(spec_set=["pcr_read"])
                selection = object()
                value = bytes(range(32))
                tpm.pcr_read.return_value = (None, None, [value])
                self.assertEqual(node["self_measure"](tpm, selection), value)
                tpm.pcr_read.assert_called_once_with(selection)
                for invalid in ([bytes(32)], [value[:-1]], [], [value, value]):
                    tpm.pcr_read.return_value = (None, None, invalid)
                    with self.assertRaises(ValueError):
                        node["self_measure"](tpm, selection)


if __name__ == "__main__":
    unittest.main()
