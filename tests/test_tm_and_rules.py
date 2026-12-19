"""Tests for Translation Memory, dialect rules, and lexicon loading."""

from __future__ import annotations

import unittest

from halbi_translate.lexicon import HalbiLexicon
from halbi_translate.rules import apply_dialect_rules, translate_with_lexicon_and_rules
from halbi_translate.tm import TranslationMemory


class TestTMAndRules(unittest.TestCase):
    def test_lexicon_stats_honestly_unverified(self) -> None:
        lex = HalbiLexicon()
        stats = lex.stats()
        self.assertGreaterEqual(stats["core_words"], 80)
        self.assertGreaterEqual(stats["phrases"], 15)
        self.assertEqual(stats["verified_core_words"], 0)
        self.assertEqual(stats["verified_phrases"], 0)

    def test_tm_exact_and_fuzzy(self) -> None:
        tm = TranslationMemory(path="nonexistent_tm.jsonl", fuzzy_threshold=0.75)
        tm.add("Where is the village?", "गाँव कुठ आसे?", source_lang="en", target_lang="hlb", verified=True)
        exact = tm.lookup("Where is the village?", source_lang="en", target_lang="hlb")
        self.assertEqual(len(exact), 1)
        self.assertTrue(exact[0].exact)
        fuzzy = tm.lookup("Where is the vilage?", source_lang="en", target_lang="hlb")
        self.assertEqual(len(fuzzy), 1)
        self.assertFalse(fuzzy[0].exact)
        self.assertGreater(fuzzy[0].score, 0.8)

    def test_dialect_rules(self) -> None:
        base = "मी बने आसे"
        self.assertEqual(apply_dialect_rules(base, "bastar"), base)
        self.assertEqual(apply_dialect_rules(base, "kanker"), "मी बने हवे")

    def test_pp_reordering_in_fallback(self) -> None:
        lex = HalbiLexicon()
        out, conf, warnings, meta = translate_with_lexicon_and_rules(
            "water in house",
            source_lang="en",
            target_lang="hlb",
            dialect="bastar",
            lexicon=lex,
        )
        self.assertEqual(out, "पानी घर मा")
        self.assertTrue(meta.get("pp_reordered"))
        self.assertLessEqual(conf, 0.55)
        self.assertIn("fallback_to_lexicon_rules", warnings)


if __name__ == "__main__":
    unittest.main()
