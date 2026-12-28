"""One assistant message spans several JSONL lines, one content block each."""
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from token_dashboard.db import connect, expensive_prompts, init_db, model_buckets, overview_totals
from token_dashboard.scanner import scan_dir

USAGE = {
    "input_tokens": 10, "output_tokens": 200, "cache_read_input_tokens": 5000, "speed": "fast",
    "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 300},
}


def _line(uuid, parent, type_, content, ts, mid=None):
    msg = {"role": type_, "content": content}
    if mid:
        msg.update(id=mid, model="claude-opus-5-6", usage=USAGE)
    return {"uuid": uuid, "parentUuid": parent, "type": type_, "sessionId": "s1",
            "timestamp": f"2026-12-28T10:00:{ts:02d}Z", "message": msg}


def _tool(i, name="Read", field="file_path"):
    return [{"type": "tool_use", "id": f"toolu_{i}", "name": name, "input": {field: f"f{i}.py"}}]


LINES = [
    _line("u1", None, "user", "fix the bug", 1),
    {"uuid": "at1", "parentUuid": "u1", "type": "attachment", "sessionId": "s1", "timestamp": "2026-12-28T10:00:02Z"},
    _line("a1", "at1", "assistant", _tool(1), 3, "m1"),
    _line("a2", "a1", "assistant", _tool(2), 4, "m1"),
    _line("a3", "a2", "assistant", _tool(3), 5, "m1"),
]


class BlockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "projects")
        os.makedirs(os.path.join(self.root, "p"))
        self.file = os.path.join(self.root, "p", "s1.jsonl")
        self.db = os.path.join(self.tmp.name, "t.db")

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, lines, mode="w"):
        with open(self.file, mode, encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(x) + "\n" for x in lines)

    def _check(self):
        with connect(self.db) as c:
            tools = [r[0] for r in c.execute("SELECT target FROM tool_calls ORDER BY target")]
            msgs = c.execute("SELECT * FROM messages WHERE type='assistant'").fetchall()
        self.assertEqual(tools, ["f1.py", "f2.py", "f3.py"])
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]["output_tokens"], 200)
        self.assertEqual(msgs[0]["speed"], "fast")
        self.assertEqual(msgs[0]["parent_uuid"], "at1")
        self.assertEqual(sorted(t["target"] for t in json.loads(msgs[0]["tool_calls_json"])),
                         ["f1.py", "f2.py", "f3.py"])
        prompts = expensive_prompts(self.db)
        self.assertEqual([p["prompt_text"] for p in prompts], ["fix the bug"])
        self.assertEqual(prompts[0]["model"], "claude-opus-5-6")

    def test_every_block_is_kept(self):
        init_db(self.db)
        self._write(LINES)
        scan_dir(self.root, self.db)
        self._check()

    def test_tool_results_are_not_counted_as_prompts(self):
        init_db(self.db)
        result = [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "ok"}]
        self._write(LINES + [_line("u2", "a3", "user", result, 6)])
        scan_dir(self.root, self.db)
        self.assertEqual(overview_totals(self.db)["turns"], 1)

    def test_full_rescan_is_idempotent(self):
        init_db(self.db)
        self._write(LINES)
        for _ in range(3):
            with connect(self.db) as c:
                c.execute("DELETE FROM files")
                c.commit()
            scan_dir(self.root, self.db)
        self._check()

    def test_message_split_across_scans(self):
        init_db(self.db)
        self._write(LINES[:3])
        scan_dir(self.root, self.db)
        self._write(LINES[3:], "a")
        scan_dir(self.root, self.db)
        self._check()

    def test_upgrade_replays_files_and_keeps_deleted_transcripts(self):
        # A 1.0.0 database: no speed / tool_use_id, only the last block stored.
        with closing(sqlite3.connect(self.db)) as c:
            c.executescript("""
              CREATE TABLE files (path TEXT PRIMARY KEY, mtime REAL NOT NULL, bytes_read INTEGER NOT NULL, scanned_at REAL NOT NULL);
              CREATE TABLE messages (uuid TEXT PRIMARY KEY, parent_uuid TEXT, session_id TEXT NOT NULL, project_slug TEXT NOT NULL,
                cwd TEXT, git_branch TEXT, cc_version TEXT, entrypoint TEXT, type TEXT NOT NULL, is_sidechain INTEGER NOT NULL DEFAULT 0,
                agent_id TEXT, timestamp TEXT NOT NULL, model TEXT, stop_reason TEXT, prompt_id TEXT, message_id TEXT,
                input_tokens INTEGER NOT NULL DEFAULT 0, output_tokens INTEGER NOT NULL DEFAULT 0, cache_read_tokens INTEGER NOT NULL DEFAULT 0,
                cache_create_5m_tokens INTEGER NOT NULL DEFAULT 0, cache_create_1h_tokens INTEGER NOT NULL DEFAULT 0,
                prompt_text TEXT, prompt_chars INTEGER, tool_calls_json TEXT);
              CREATE TABLE tool_calls (id INTEGER PRIMARY KEY AUTOINCREMENT, message_uuid TEXT NOT NULL, session_id TEXT NOT NULL,
                project_slug TEXT NOT NULL, tool_name TEXT NOT NULL, target TEXT, result_tokens INTEGER, is_error INTEGER NOT NULL DEFAULT 0, timestamp TEXT NOT NULL);
              INSERT INTO messages (uuid,parent_uuid,session_id,project_slug,type,timestamp,model,message_id,output_tokens)
                VALUES ('a3','a2','s1','p','assistant','2026-12-28T10:00:05Z','claude-opus-5-6','m1',200),
                       ('gone','x','s0','p','assistant','2026-10-01T10:00:00Z','claude-opus-5-5','m0',77);
              INSERT INTO tool_calls (message_uuid,session_id,project_slug,tool_name,target,timestamp)
                VALUES ('a3','s1','p','Read','f3.py','2026-12-28T10:00:05Z');
            """)
        self._write(LINES)
        with connect(self.db) as c:
            st = os.stat(self.file)
            c.execute("INSERT INTO files VALUES (?,?,?,0)", (self.file, st.st_mtime, st.st_size))
            c.commit()
        init_db(self.db)
        scan_dir(self.root, self.db)
        with connect(self.db) as c:
            gone = c.execute("SELECT output_tokens, speed FROM messages WHERE uuid='gone'").fetchone()
            self.assertEqual(tuple(gone), (77, None))
            c.execute("DELETE FROM messages WHERE uuid='gone'")
            c.commit()
        self._check()


class BucketTests(unittest.TestCase):
    def test_threshold_is_per_message_and_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "t.db")
            init_db(db)
            with connect(db) as c:
                for i, (inp, read) in enumerate([(60_000, 40_000), (60_000, 40_001), (60_000, 0)]):
                    c.execute(
                        "INSERT INTO messages (uuid, session_id, project_slug, type, timestamp, model, input_tokens, cache_read_tokens)"
                        " VALUES (?, 's', 'p', 'assistant', '2026-12-28', 'claude-haiku-5-5', ?, ?)", (str(i), inp, read))
                c.commit()
                idx = {r["name"] for r in c.execute("PRAGMA index_list(tool_calls)")}
            rows = {r["long_prompt"]: r["turns"] for r in model_buckets(db, 100_000)}
        self.assertEqual(rows, {0: 2, 1: 1})
        self.assertIn("idx_tools_message", idx)


if __name__ == "__main__":
    unittest.main()
