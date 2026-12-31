import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from token_dashboard import i18n
from token_dashboard.db import connect, init_db
from token_dashboard.tips import repeated_target_tips

ROOT = Path(__file__).resolve().parent.parent
HEBREW = re.compile("[\u0590-\u05ff]")
LOCALES = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "web" / "locales").glob("*.json")}
WEB_FILES = [ROOT / "web" / n for n in ("app.js", "charts.js", "i18n.js", "index.html")]
WEB_FILES += sorted((ROOT / "web" / "routes").glob("*.js"))
PY_FILES = [ROOT / "cli.py", *sorted((ROOT / "token_dashboard").glob("*.py"))]


class LocaleFileTests(unittest.TestCase):
    def test_both_languages_exist(self):
        self.assertEqual(set(LOCALES), {"he", "en"})

    def test_same_keys_placeholders_and_tags(self):
        en = LOCALES["en"]
        for code, table in LOCALES.items():
            self.assertEqual(set(table), set(en), code)
            for key, text in table.items():
                self.assertTrue(text.strip(), f"{code}:{key} is empty")
                for pattern in (r"\{\w+\}", r"</?\w+>"):
                    self.assertEqual(sorted(re.findall(pattern, text)), sorted(re.findall(pattern, en[key])), f"{code}:{key}")

    def test_english_has_no_hebrew(self):
        for key, text in LOCALES["en"].items():
            # The switch names the language it leads to, in that language.
            if key != "lang.switch_label":
                self.assertIsNone(HEBREW.search(text), key)

    def test_no_long_dashes(self):
        for code, table in LOCALES.items():
            for key, text in table.items():
                self.assertNotRegex(text, "[\u2013\u2014]", f"{code}:{key}")


class SourceTests(unittest.TestCase):
    def test_no_hebrew_left_in_code(self):
        for path in WEB_FILES + PY_FILES:
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                self.assertIsNone(HEBREW.search(line), f"{path.name}:{n}")

    def test_every_key_is_defined_and_used(self):
        code = "\n".join(p.read_text(encoding="utf-8") for p in WEB_FILES + PY_FILES)
        quoted = set(re.findall(r"""['"]([a-z_]+(?:\.[a-z0-9_]+)+)['"]""", code))
        called = set(re.findall(r"""\bt\((?:lang, )?['"]([^'"]+)['"]""", code))
        self.assertGreater(len(called), 50)
        self.assertEqual(called - set(LOCALES["en"]), set())
        self.assertEqual(set(LOCALES["en"]) - quoted, set())


class TranslateTests(unittest.TestCase):
    def test_languages(self):
        self.assertEqual(i18n.t("en", "nav.sessions"), "Sessions")
        self.assertEqual(i18n.t("he", "nav.sessions"), "שיחות")

    def test_unknown_language_falls_back_to_english(self):
        self.assertEqual(i18n.t("xx", "nav.sessions"), "Sessions")

    def test_values_are_inserted_literally(self):
        text = i18n.t("en", "tip.repeat_file.title", target="a{n}$&.py", n=3)
        self.assertIn("a{n}$&.py", text)
        self.assertIn("3", text)

    def test_pick_reads_language_tags(self):
        for raw, want in (("he", "he"), ("he-IL", "he"), ("iw_IL.UTF-8", "he"), ("EN_us", "en"),
                          ("fr-FR", None), ("../he", None), ("", None), (None, None)):
            self.assertEqual(i18n.pick(raw), want, raw)

    def test_resolve_order(self):
        with mock.patch.object(i18n, "detect_system", return_value="he"):
            with mock.patch.dict(os.environ, {"TOKEN_MANAGER_LANG": "en"}):
                self.assertEqual(i18n.resolve("he"), "he")
                self.assertEqual(i18n.resolve(None), "en")
            with mock.patch.dict(os.environ, {"TOKEN_MANAGER_LANG": "nope"}):
                self.assertEqual(i18n.resolve(None), "he")

    def test_posix_detection(self):
        with mock.patch.object(i18n.sys, "platform", "linux"):
            for env, want in (({"LANG": "he_IL.UTF-8"}, "he"), ({"LANG": "en_US.UTF-8"}, "en"), ({"LANG": "de_DE"}, "en"),
                              ({"LC_ALL": "en_US", "LANG": "he_IL"}, "en"), ({}, "en")):
                with mock.patch.dict(os.environ, env, clear=True):
                    self.assertEqual(i18n.detect_system(), want, env)


class TipLanguageTests(unittest.TestCase):
    def test_tip_text_follows_language_and_key_does_not(self):
        db = os.path.join(tempfile.mkdtemp(), "t.db")
        init_db(db)
        with connect(db) as c:
            c.execute("INSERT INTO messages (uuid, session_id, project_slug, type, timestamp) VALUES ('m','s','p','assistant','2026-04-15T00:00:00Z')")
            for _ in range(15):
                c.execute("INSERT INTO tool_calls (message_uuid, session_id, project_slug, tool_name, target, timestamp, is_error) VALUES ('m','s','p','Read','a.py','2026-04-15T00:00:00Z',0)")
            c.commit()
        en = repeated_target_tips(db, today_iso="2026-04-19T00:00:00", lang="en")[0]
        he = repeated_target_tips(db, today_iso="2026-04-19T00:00:00", lang="he")[0]
        self.assertIsNone(HEBREW.search(en["title"] + en["body"]))
        self.assertIsNotNone(HEBREW.search(he["title"]))
        self.assertEqual(en["key"], he["key"])


if __name__ == "__main__":
    unittest.main()
