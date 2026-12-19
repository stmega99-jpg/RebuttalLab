import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from wildchat import analyze


SAMPLE = Path(__file__).resolve().with_name("sample.jsonl")
SCRIPT = SAMPLE.with_name("wildchat.py")


def conversation(*texts):
    return {"language": "English", "conversation": [
        {"role": "user", "content": text} for text in texts
    ]}


def cli(*args):
    # Exercise redirected output on Windows even when the parent uses UTF-8.
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *map(str, args)],
        capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp932"},
        timeout=30,
    )


class TestLab(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="見本 ")
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.data = self.directory / "例（見本）.jsonl"

    def write_rows(self, *rows):
        self.data.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def test_followup_denominators(self):
        r = analyze([SAMPLE], ["ＥＸＡＭＰＬＥ c"], "English", followup=True)
        self.assertEqual([r[k] for k in ("scanned", "excluded_language", "language_rows",
                                         "no_eligible_text", "eligible_rows", "matched_rows")],
                         [4, 1, 3, 1, 2, 1])
        self.assertEqual(r["fraction_all"], 1 / 3)
        self.assertEqual(r["fraction_eligible"], r["fraction"])
        self.assertEqual(r["fraction"], 1 / 2)
        self.assertAlmostEqual(r["wilson95_if_iid"][0], .0945312, places=6)
        self.assertAlmostEqual(r["wilson95_all_if_iid"][0], .061492, places=6)
        self.assertEqual(r["sample_file_row_1based"], {"match": [[1, 1]], "other": [[1, 2]]})

    def test_role_and_multiple_hits_per_conversation(self):
        self.assertEqual(analyze([SAMPLE], ["Example B"])["matched_rows"], 0)
        self.assertEqual(analyze([SAMPLE], ["Example B"], role="assistant")["matched_rows"], 1)
        r = analyze([SAMPLE], ["Example D"], role="assistant", followup=True)
        self.assertEqual((r["matched_rows"], r["eligible_rows"]), (1, 1))
        self.assertEqual(analyze([SAMPLE], ["Example C", "Example A"])["matched_rows"], 3)

    def test_no_language_matches(self):
        r = analyze([SAMPLE], ["Example"], "Spanish")
        for field in ("fraction", "fraction_all", "fraction_eligible",
                      "wilson95_all_if_iid", "wilson95_if_iid"):
            self.assertIsNone(r[field], field)

    def test_no_eligible_text(self):
        self.write_rows(conversation("Example A"), conversation(None, " ", "Example A"))
        r = analyze([self.data], ["Example A"], followup=True)
        self.assertEqual(r["fraction_all"], 0)
        self.assertIsNone(r["fraction_eligible"])
        self.assertEqual(r["no_eligible_text"], 2)

    def test_first_nonempty_turn_is_skipped(self):
        self.write_rows(conversation(None, " ", "Example A", "", "Example B"))
        for term, expected in (("Example A", 0), ("Example B", 1)):
            r = analyze([self.data], [term], followup=True)
            self.assertEqual((r["matched_rows"], r["eligible_rows"]), (expected, 1))

    def test_literal_whitespace_is_preserved(self):
        self.write_rows(conversation("Example C"), conversation(" Example C "))
        r = analyze([self.data], [" Example C "], include_terms=True)
        self.assertEqual(r["matched_rows"], 1)
        self.assertEqual(r["terms_any_nfkc_casefold"], [" example c "])

    def test_reject_invalid_arguments(self):
        with self.assertRaises(ValueError):
            analyze([SAMPLE, SAMPLE], ["Example"])
        for terms, kwargs in (([], {}), ([" "], {}), (["Example"], {"sample": -1}),
                              (["Example"], {"language": "  "}), (["Example"], {"language": " English "})):
            with self.subTest(terms=terms, kwargs=kwargs), self.assertRaises(ValueError):
                analyze([SAMPLE], terms, **kwargs)

    def test_language_required_only_when_filtering(self):
        for field in ({}, {"language": None}, {"language": ""}):
            self.write_rows({"conversation": conversation("Example")["conversation"], **field})
            with self.subTest(field=field):
                self.assertEqual(analyze([self.data], ["Example"])["matched_rows"], 1)
            result = analyze([self.data], ["Example"], language="English")
            self.assertEqual((result["unknown_language"],result["language_rows"]), (1,0))

    def test_invalid_schema(self):
        for turns in (None, [None], [{"content": "Example"}], [{"role": "user"}],
                      [{"role": None, "content": "Example"}], [{"role": "user", "content": 3}]):
            self.write_rows({"conversation": turns})
            with self.subTest(turns=turns), self.assertRaises(ValueError):
                analyze([self.data], ["Example"])

    def test_jsonl_bom_and_physical_lines(self):
        self.data.write_text(
            "\n" + json.dumps(conversation("Example A")) + "\n  \n" +
            json.dumps(conversation("Example B")), encoding="utf-8-sig",
        )
        r = analyze([self.data], ["Example B"])
        self.assertEqual(r["scanned"], 2)
        self.assertEqual(r["sample_file_row_1based"], {"match": [[1, 4]], "other": [[1, 2]]})

    def test_jsonl_duplicate_keys_are_rejected(self):
        self.data.write_text('\n{"conversation":[{"role":"user","content":"A","content":"B"}]}',
                             encoding="utf8")
        with self.assertRaisesRegex(ValueError, "line 2"):
            analyze([self.data], ["B"])

    def test_fingerprints_and_private_defaults(self):
        self.write_rows(conversation("Example A"))
        r = analyze([self.data], ["Example A"], sample=0, seed=9, dataset_version="v1")
        self.assertEqual(r["files"][0]["sha256"], hashlib.sha256(self.data.read_bytes()).hexdigest())
        self.assertEqual(r["terms_sha256"], hashlib.sha256(b'["example a"]').hexdigest())
        self.assertEqual((r["sample"], r["seed"], r["dataset_version"]), (0, 9, "v1"))
        self.assertEqual(r["environment"]["script_sha256"], hashlib.sha256(SCRIPT.read_bytes()).hexdigest())
        self.assertTrue(r["environment"]["python"])
        self.assertTrue(r["environment"]["unicode"])
        self.assertEqual(r["sample_file_row_1based"], {"match": [], "other": []})
        self.assertNotIn("terms_any_nfkc_casefold", r)
        output = json.dumps(r, ensure_ascii=False)
        self.assertNotIn("example a", output.casefold())
        self.assertNotIn(self.data.name, output)
        self.write_rows(conversation("Example B"))
        changed = analyze([self.data], ["Example B"])
        self.assertEqual(r["files"][0]["bytes"], changed["files"][0]["bytes"])
        self.assertNotEqual(r["files"][0]["sha256"], changed["files"][0]["sha256"])
        self.assertNotEqual(r["terms_sha256"], changed["terms_sha256"])

    def test_cli_unicode_in_cp932_environment(self):
        term = "例🙂é"
        self.write_rows(conversation(term))
        # v2.2 (I-05): a term with Japanese script needs an explicit matching mode.
        self.assertNotEqual(cli(self.data, "--term", term).returncode, 0)
        result = cli(self.data, "--term", term, "--include-terms", "--dataset-version", "v1",
                     "--match", "substring")
        self.assertEqual(result.returncode, 0, result.stderr)
        r = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(r["terms_any_nfkc_casefold"], [term])
        self.assertEqual((r["matched_rows"], r["dataset_version"]), (1, "v1"))

    def test_cli_malformed_input_does_not_echo_private_data(self):
        invalid = self.directory / "Example.jsonl"
        invalid.write_text('{"conversation": "Example A"', encoding="utf-8")
        result = cli(invalid, "--term", "Example B")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertTrue(result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertNotIn(b"Example", result.stderr)

    def test_cli_terms_file_is_private_and_exclusive(self):
        terms_path = self.directory / "Example.json"
        terms_path.write_text('["Example A","例"]', encoding="utf-8")
        # v2.2 (I-05): a term with Japanese script needs an explicit matching mode.
        self.assertNotEqual(cli(SAMPLE, "--terms-file", terms_path).returncode, 0)
        result = cli(SAMPLE, "--terms-file", terms_path, "--match", "substring")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"example", result.stdout.lower())
        r = json.loads(result.stdout)
        self.assertEqual(r["matched_rows"], 2)
        self.assertNotIn("terms_any_nfkc_casefold", r)
        self.assertEqual(r["terms_sha256"], hashlib.sha256('["example a","例"]'.encode()).hexdigest())
        both = cli(SAMPLE, "--terms-file", terms_path, "--term", "Example B")
        self.assertNotEqual(both.returncode, 0)

    def test_parquet_directory_and_sorted_shards(self):
        rows = [json.loads(line) for line in SAMPLE.read_text(encoding="utf8").splitlines()]
        paths = [self.directory / name for name in ("a.parquet", "b.parquet")]
        pq.write_table(pa.Table.from_pylist(rows[2:]), paths[1])
        pq.write_table(pa.Table.from_pylist(rows[:2]), paths[0])
        result = cli(self.directory, "--term", "例", "--term", "Example C", "--sample", "1",
                     "--match", "substring")
        self.assertEqual(result.returncode, 0, result.stderr)
        r = json.loads(result.stdout)
        self.assertEqual(r["matched_rows"], 4)
        self.assertEqual(r["environment"]["pyarrow"], pa.__version__)
        self.assertEqual(len(r["sample_file_row_1based"]["match"]), 1)
        self.assertEqual([entry["sha256"] for entry in r["files"]],
                         [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths])

    def test_missing_parquet_columns(self):
        path = self.directory / "例.parquet"
        pq.write_table(pa.table({"language": ["English"]}), path)
        with self.assertRaises(ValueError):
            analyze([path], ["Example"])
        pq.write_table(pa.table({"conversation": [conversation("Example")["conversation"]]}), path)
        self.assertEqual(analyze([path], ["Example"])["matched_rows"], 1)
        with self.assertRaises(ValueError):
            analyze([path], ["Example"], language="English")

    def test_reproducible_sample_across_batches_and_files(self):
        paths = [self.directory / name for name in ("a.parquet", "b.parquet")]
        # v2.2 (I-04): identical bytes are one input, so the shards differ in row-group size.
        for path, size in zip(paths, (90, 120)):
            rows = [conversation("Example A"), conversation("Example B")] * 180
            pq.write_table(pa.Table.from_pylist(rows), path, row_group_size=size)
        r = analyze(paths, ["Example A"], sample=17, seed=15)
        self.assertEqual((r["scanned"], r["matched_rows"]), (720, 360))
        refs = r["sample_file_row_1based"]
        self.assertEqual(refs, analyze(paths, ["Example A"], sample=17, seed=15)["sample_file_row_1based"])
        self.assertNotEqual(refs, analyze(paths, ["Example A"], sample=17, seed=16)["sample_file_row_1based"])
        for group, parity in (("match", 1), ("other", 0)):
            self.assertEqual(len(refs[group]), 17)
            self.assertEqual(len(set(map(tuple, refs[group]))), 17)
            for file_id, row in refs[group]:
                self.assertIn(file_id, (1, 2))
                self.assertTrue(1 <= row <= 360)
                self.assertEqual(row % 2, parity)
