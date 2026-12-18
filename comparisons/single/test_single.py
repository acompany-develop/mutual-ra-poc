# SPDX-License-Identifier: MIT

import ast
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from comparisons.single.prepare import prepare


def functions(body):
    return {fn.name: fn for fn in body if isinstance(fn, ast.FunctionDef)}


def without_qualifying_data(body):
    return ast.unparse(
        [stmt for stmt in body if getattr(stmt, "name", None) != "qualifying_data"]
    )


class SingleFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        output = Path(tmp.name)
        prepare(output)
        self.node = output / "node.py"
        self.roles = functions(ast.parse(self.node.read_bytes()).body)

    def test_each_role_preserves_its_complete_template_body(self):
        template = Path(__file__).resolve().parents[2] / "template.json"
        for node in json.loads(template.read_bytes()):
            name = node["node-id"].removeprefix("__") + "_main"
            with self.subTest(role=name):
                body = self.roles[name].body
                helpers = functions(body)
                # Check the new argument before comparing the original call sites.
                for caller, identity in (
                    ("tpm_attest", "ME"),
                    ("verify_quote", "PEER"),
                ):
                    calls = [
                        call
                        for call in ast.walk(helpers[caller])
                        if isinstance(call, ast.Call)
                        and ast.unparse(call.func) == "qualifying_data"
                    ]
                    self.assertEqual(len(calls), 1)
                    argument = calls[0].args.pop()
                    self.assertEqual(ast.unparse(argument), identity)
                expected = re.sub(r"(?m)^PEER_SRC = .*$", "", node["code"])
                expected = expected.replace(
                    'hashlib.sha256(PEER_SRC.encode("utf-8")).hexdigest()', "self_ref"
                ).replace("peer ref (self-computed)", "peer ref (own file)")
                self.assertEqual(
                    without_qualifying_data(body),
                    without_qualifying_data(ast.parse(expected).body),
                )

    def test_qualifying_data_binds_the_attester_id(self):
        inputs = (bytes(range(32)), b"own", b"peer", b"k" * 32)
        for name in ("NODE1_main", "NODE2_main"):
            with self.subTest(role=name):
                # Run only the nested helper, without starting either node.
                helper = functions(self.roles[name].body)["qualifying_data"]
                namespace = {"hashlib": hashlib}
                exec(ast.unparse(helper), namespace)
                qualify = namespace["qualifying_data"]
                for node_id in ("__NODE1", "__NODE2"):
                    expected = hashlib.sha256(
                        b"".join(inputs) + node_id.encode("ascii")
                    )
                    self.assertEqual(qualify(*inputs, node_id), expected.digest())
                with self.assertRaises(ValueError):
                    qualify(b"short", *inputs[1:], "__NODE1")

    def test_rejects_invalid_node_id(self):
        result = subprocess.run(
            [sys.executable, self.node, "NODE3"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertEqual(result.returncode, 2, result.stderr)


if __name__ == "__main__":
    unittest.main()
