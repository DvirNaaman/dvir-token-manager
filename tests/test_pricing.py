import os
import unittest

from token_dashboard.pricing import (
    load_pricing, cost_for, costs_by_model, format_for_user, long_prompt_threshold,
)

PRICING = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "pricing.json"))


class CostTests(unittest.TestCase):
    def setUp(self):
        self.p = load_pricing(PRICING)

    def _u(self, **kw):
        base = {
            "input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0,
            "cache_create_5m_tokens": 0, "cache_create_1h_tokens": 0,
        }
        base.update(kw)
        return base

    def test_known_opus_input_cost(self):
        c = cost_for("claude-opus-5", self._u(input_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 5.00, places=4)
        self.assertFalse(c["estimated"])

    def test_known_sonnet_output_cost(self):
        c = cost_for("claude-sonnet-5", self._u(output_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 10.00, places=4)

    def test_known_fable_output_cost(self):
        c = cost_for("claude-fable-5", self._u(output_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 50.00, places=4)
        self.assertFalse(c["estimated"])

    def test_unknown_opus_falls_back(self):
        c = cost_for("claude-opus-9-9-experimental", self._u(input_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 4.00, places=4)
        self.assertTrue(c["estimated"])

    def test_unknown_fable_falls_back(self):
        c = cost_for("claude-fable-9-experimental", self._u(input_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 8.00, places=4)
        self.assertTrue(c["estimated"])

    def test_context_variant_prices_as_base_model(self):
        # Claude Code writes "claude-opus-5[1m]" into the transcript; the 1M
        # window bills at the base rate, so it must resolve exactly, not via
        # the tier guess.
        c = cost_for("claude-opus-5[1m]", self._u(input_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 5.00, places=4)
        self.assertFalse(c["estimated"])

    def test_dated_snapshot_prices_as_base_model(self):
        # Real transcripts carry ids like claude-haiku-4-5-20251001.
        c = cost_for("claude-haiku-4-5-20251001", self._u(output_tokens=1_000_000), self.p)
        self.assertAlmostEqual(c["usd"], 5.00, places=4)
        self.assertFalse(c["estimated"])

    def test_unknown_unparseable_returns_none(self):
        c = cost_for("custom-local-model", self._u(input_tokens=9999), self.p)
        self.assertIsNone(c["usd"])

    def test_cache_read_cheaper_than_input(self):
        c_in = cost_for("claude-opus-5", self._u(input_tokens=1_000_000), self.p)
        c_cr = cost_for("claude-opus-5", self._u(cache_read_tokens=1_000_000), self.p)
        self.assertLess(c_cr["usd"], c_in["usd"])

    def test_every_model_entry_has_all_rate_fields(self):
        required = {"tier", "input", "output", "cache_read", "cache_create_5m", "cache_create_1h"}
        for name, rates in self.p["models"].items():
            self.assertTrue(required <= set(rates), f"{name} is missing {required - set(rates)}")
            self.assertIn(rates["tier"], self.p["tier_fallback"], f"{name} has an unknown tier")

    def test_current_models_match_list_prices(self):
        # (input, output, cache read) per 1M tokens, Anthropic list, 2026-12-28.
        expected = {
            "claude-fable-5-2":  (8, 40, 0.20),
            "claude-fable-5-1":  (10, 50, 0.25),
            "claude-opus-5-6":   (4, 20, 0.20),
            "claude-opus-5-5":   (4, 20, 0.20),
            "claude-sonnet-5-6": (2, 10, 0.10),
            "claude-sonnet-5-5": (2, 10, 0.10),
            "claude-sonnet-5":   (2, 10, 0.20),
            "claude-haiku-5-5":  (0.10, 0.50, 0.01),
        }
        for model, (inp, out, read) in expected.items():
            for field, usd in (("input_tokens", inp), ("output_tokens", out), ("cache_read_tokens", read)):
                c = cost_for(model, self._u(**{field: 1_000_000}), self.p)
                self.assertAlmostEqual(c["usd"], usd, places=4, msg=f"{model} {field}")
                self.assertFalse(c["estimated"], model)

    def test_long_prompt_rate_applies_only_where_it_exists(self):
        self.assertEqual(long_prompt_threshold(self.p), 100_000)
        u = self._u(input_tokens=1_000_000, output_tokens=1_000_000)
        self.assertAlmostEqual(cost_for("claude-haiku-5-5", u, self.p, long_prompt=True)["usd"], 3.00, places=4)
        self.assertAlmostEqual(cost_for("claude-opus-5-6", u, self.p, long_prompt=True)["usd"], 24.00, places=4)

    def test_fast_mode_rate(self):
        u = self._u(input_tokens=1_000_000, output_tokens=1_000_000, cache_read_tokens=1_000_000)
        self.assertAlmostEqual(cost_for("claude-opus-5-6", u, self.p, speed="fast")["usd"], 48.40, places=4)
        self.assertFalse(cost_for("claude-opus-5-6", u, self.p, speed="fast")["estimated"])
        # No published fast rate: fall back to the standard one, but say so.
        c = cost_for("claude-sonnet-5-6", u, self.p, speed="fast")
        self.assertAlmostEqual(c["usd"], 12.10, places=4)
        self.assertTrue(c["estimated"])

    def test_costs_by_model_merges_buckets(self):
        def b(model, speed, long_prompt, tok):
            return {"model": model, "speed": speed, "long_prompt": long_prompt, "turns": 1,
                    **self._u(input_tokens=tok)}
        rows = costs_by_model([
            b("claude-haiku-5-5", None, 0, 1_000_000),
            b("claude-haiku-5-5", "standard", 1, 1_000_000),
            b("claude-opus-9", None, 0, 1_000_000),
            b("<synthetic>", None, 0, 0),
        ], self.p)
        by = {r["model"]: r for r in rows}
        self.assertAlmostEqual(by["claude-haiku-5-5"]["cost_usd"], 0.60, places=4)
        self.assertEqual(by["claude-haiku-5-5"]["turns"], 2)
        self.assertFalse(by["claude-haiku-5-5"]["cost_estimated"])
        self.assertTrue(by["claude-opus-9"]["cost_estimated"])
        # Placeholder rows carry no tokens, so there is nothing to estimate.
        self.assertFalse(by["<synthetic>"]["cost_estimated"])


class PlanFormatTests(unittest.TestCase):
    def setUp(self):
        self.p = load_pricing(PRICING)

    def test_api_plan_returns_raw(self):
        out = format_for_user(12.34, "api", self.p)
        self.assertEqual(out["display_usd"], 12.34)
        self.assertIsNone(out["subscription_usd"])

    def test_pro_plan_returns_subscription_subtitle(self):
        out = format_for_user(12.34, "pro", self.p)
        self.assertEqual(out["subscription_usd"], 20)
        self.assertIn("Pro", out["subtitle"])


if __name__ == "__main__":
    unittest.main()
