"""
Comprehensive Test Suite for Project MOO (ALPHA-BOVINE).
Tests data loading, factors, ML predictors, risk managers, backtester, and paper trader.
"""

import os
import sys
import tempfile
import unittest
import numpy as np
import pandas as pd

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import COMMODITY_SPECS, CATTLE_CRUSH_CONFIG, RISK_CONFIG, ENSO_CONFIG, SUPER_ELNINO_FACTOR_WEIGHTS
from data.mock_generator import BovineSyntheticDataGenerator
from data.data_loader import UnifiedDataLoader
from data.macro_fetcher import MacroDataFetcher
from factors.crush_spread import CattleCrushFactor
from factors.sentiment_cot import COTSentimentFactor
from factors.seasonality import BovineSeasonalityFactor
from factors.macro_weather import MacroWeatherFactor
from factors.technical import BovineTechnicalFactors
from factors.factor_engine import BovineFactorEngine
from models.ml_predictor import BovineMLAlphaModel
from models.strategy import BovineQuantitativeStrategy
from models.options_lrp import Black76OptionPricer
from execution.risk_manager import BovineRiskManager, PositionRiskState
from execution.paper_trader import BovinePaperTrader
from execution.alerts import BovineAlertEngine
from execution.broker_adapter import LocalPaperBrokerAdapter
from backtest.backtester import BovineBacktester
from backtest.metrics import PerformanceMetrics


class TestBovineTradingSystem(unittest.TestCase):
    """Unit and Integration tests for all components of the Bovine Trading System."""

    @classmethod
    def setUpClass(cls):
        cls.mock_gen = BovineSyntheticDataGenerator(seed=42)
        cls.market_data = cls.mock_gen.generate_full_market_history(start_date="2020-01-01", end_date="2024-01-01")

    def test_mock_data_generation(self):
        """Verify mock data generates all necessary assets with proper shapes and columns."""
        self.assertIn("LE=F", self.market_data)
        self.assertIn("GF=F", self.market_data)
        self.assertIn("ZC=F", self.market_data)
        self.assertIn("COT_LE", self.market_data)
        self.assertIn("DROUGHT", self.market_data)

        df_le = self.market_data["LE=F"]
        self.assertTrue(len(df_le) > 500)
        self.assertTrue(all(col in df_le.columns for col in ["Open", "High", "Low", "Close", "Volume"]))
        self.assertTrue((df_le["High"] >= df_le["Low"]).all())

    def test_cattle_crush_factor(self):
        """Verify Cattle Crush and Feedlot Margin calculations."""
        calc = CattleCrushFactor()
        live = self.market_data["LE=F"]["Close"]
        feeder = self.market_data["GF=F"]["Close"]
        corn = self.market_data["ZC=F"]["Close"]

        crush_df = calc.calculate_crush_metrics(live, feeder, corn)
        self.assertIn("CrushMargin_Head", crush_df.columns)
        self.assertIn("FeederLiveRatio", crush_df.columns)
        self.assertIn("Margin_ZScore", crush_df.columns)

        # Verify factor score is within [-1.0, +1.0]
        score = calc.compute_factor_score(live, feeder, corn, target_asset="LE=F")
        self.assertTrue((score >= -1.0).all() and (score <= 1.0).all())

    def test_cot_sentiment_factor(self):
        """Verify CFTC COT smart money factor score."""
        cot_calc = COTSentimentFactor()
        cot_df = self.market_data["COT_LE"]
        score = cot_calc.compute_factor_score(cot_df, target_asset="LE=F")
        self.assertTrue(len(score) == len(cot_df))
        self.assertTrue((score >= -1.0).all() and (score <= 1.0).all())

    def test_seasonality_factor(self):
        """Verify biological bovine seasonality score."""
        seas_calc = BovineSeasonalityFactor()
        score = seas_calc.compute_factor_score(self.market_data["LE=F"]["Close"], target_asset="LE=F")
        self.assertTrue(len(score) == len(self.market_data["LE=F"]))
        self.assertTrue((score >= -1.0).all() and (score <= 1.0).all())

    def test_macro_weather_factor(self):
        """Verify Drought and Macro DXY score."""
        macro_calc = MacroWeatherFactor()
        score = macro_calc.compute_factor_score(
            drought_df=self.market_data["DROUGHT"],
            dxy_df=self.market_data["DX-Y.NYB"],
            live_price=self.market_data["LE=F"]["Close"],
            hogs_price=self.market_data["HE=F"]["Close"],
            target_asset="LE=F"
        )
        self.assertTrue((score >= -1.0).all() and (score <= 1.0).all())

    def test_technical_factors(self):
        """Verify Kalman trend, ATR, RSI, Garman-Klass volatility, MACD, Bollinger Squeeze, and CMO."""
        df = self.market_data["LE=F"]
        atr = BovineTechnicalFactors.calculate_atr(df)
        self.assertTrue((atr.dropna() > 0).all())

        rsi = BovineTechnicalFactors.calculate_rsi(df["Close"])
        self.assertTrue((rsi.dropna() >= 0).all() and (rsi.dropna() <= 100).all())

        kalman = BovineTechnicalFactors.calculate_kalman_trend(df["Close"])
        self.assertEqual(len(kalman), len(df))

        vol = BovineTechnicalFactors.calculate_garman_klass_vol(df)
        self.assertTrue((vol.dropna() > 0).all())

        # v2.0 indicators: MACD, Bollinger Squeeze, Chande Momentum
        macd_sig = BovineTechnicalFactors.calculate_macd_signal(df["Close"])
        self.assertTrue((macd_sig >= -1.0).all() and (macd_sig <= 1.0).all())

        squeeze = BovineTechnicalFactors.calculate_bollinger_squeeze(df)
        self.assertTrue((squeeze >= -1.0).all() and (squeeze <= 1.0).all())

        cmo = BovineTechnicalFactors.calculate_chande_momentum(df["Close"])
        self.assertTrue((cmo >= -1.0).all() and (cmo <= 1.0).all())

        tech_calc = BovineTechnicalFactors()
        score = tech_calc.compute_factor_score(df)
        self.assertTrue((score >= -1.0).all() and (score <= 1.0).all())

    def test_factor_engine(self):
        """Verify factor aggregation, composite alpha, and IC calculations."""
        engine = BovineFactorEngine()
        factors_df = engine.compute_all_factors(self.market_data, target_asset="LE=F")
        self.assertEqual(len(factors_df.columns), 6)
        self.assertIn("corn_velocity", factors_df.columns)
        self.assertIn("crush_margin", factors_df.columns)

        composite = engine.compute_composite_alpha(factors_df)
        self.assertTrue((composite >= -1.0).all() and (composite <= 1.0).all())

        ic = engine.calculate_factor_ic(factors_df, self.market_data["LE=F"]["Close"])
        self.assertIn("crush_margin", ic)
        self.assertIn("cot_sentiment", ic)
        self.assertIn("corn_velocity", ic)

        # v2.0 rolling IC and correlation matrix
        roll_ic = engine.calculate_rolling_ic(factors_df, self.market_data["LE=F"]["Close"], window=60)
        self.assertIn("corn_velocity", roll_ic.columns)

        corr_mat = engine.get_factor_correlation_matrix(factors_df)
        self.assertEqual(corr_mat.shape, (6, 6))

    def test_ml_alpha_model(self):
        """Verify ML feature engineering and walk-forward prediction."""
        engine = BovineFactorEngine()
        factors_df = engine.compute_all_factors(self.market_data, target_asset="LE=F")
        target_df = self.market_data["LE=F"]

        ml_model = BovineMLAlphaModel(forward_horizon=5, train_window=300)
        features, target = ml_model.build_features(target_df, factors_df)
        self.assertTrue(len(features) > 0)
        self.assertTrue(len(target) > 0)

        ml_score, importances = ml_model.walk_forward_train_predict(features, target, step_size=50)
        self.assertTrue((ml_score >= -1.0).all() and (ml_score <= 1.0).all())
        self.assertTrue(len(importances) > 0)

    def test_risk_manager(self):
        """Verify position sizing and trailing stop logic."""
        rm = BovineRiskManager()
        contracts = rm.calculate_position_size(
            symbol="LE=F",
            price=150.0,
            asset_volatility=0.16,
            portfolio_equity=100_000.0,
            current_drawdown=0.0,
            target_weight=1.0
        )
        self.assertGreater(contracts, 0)

        # Test stop-loss trigger
        pos = PositionRiskState(
            symbol="2022-01-01",
            entry_price=150.0,
            current_price=145.0,
            position_units=2,
            stop_loss_price=146.0,
            take_profit_price=160.0,
            trailing_high_water=150.0,
            atr_at_entry=2.0,
            unrealized_pnl=-4000.0
        )
        should_exit, reason, _ = rm.update_trailing_stops(pos, current_price=144.0, current_atr=2.0)
        self.assertTrue(should_exit)
        self.assertEqual(reason, "STOP_LOSS")

    def test_backtest_simulation(self):
        """Verify full backtesting simulation and tear-sheet metrics."""
        strat = BovineQuantitativeStrategy(enable_ml=False) # Fast test without full ML loop
        signals_df = strat.generate_signals(self.market_data, target_asset="LE=F")
        self.assertIn("kelly_fraction", signals_df.columns)
        self.assertIn("corn_velocity", signals_df.columns)

        backtester = BovineBacktester(initial_capital=100_000.0)
        bt_res = backtester.run_backtest(self.market_data, signals_df, target_symbol="LE=F")

        eq_df = bt_res["equity_curve"]
        metrics = bt_res["metrics"]
        monthly = bt_res["monthly_table"]

        self.assertTrue(len(eq_df) > 500)
        self.assertIn("sharpe_ratio", metrics)
        self.assertIn("max_drawdown_pct", metrics)
        self.assertIn("total_return_pct", metrics)
        self.assertFalse(monthly.empty)

    def test_paper_trader_scan_and_execute(self):
        """Verify live signal scan and simulated order execution."""
        trader = BovinePaperTrader()
        trader.data_loader.use_live_yf = False # Use benchmark data for instant unit test
        trader.strategy.enable_ml = False     # Disable ML walk-forward loop in unit test
        scan = trader.scan_live_signals(["LE=F", "GF=F"])
        self.assertIn("LE=F", scan)
        self.assertIn("GF=F", scan)

        self.assertIn("latest_price", scan["LE=F"])
        self.assertIn("composite_alpha", scan["LE=F"])
        self.assertIn("recommended_contracts", scan["LE=F"])

        orders = trader.execute_rebalance(scan)
        self.assertIsInstance(orders, list)
        self.assertGreater(trader.portfolio["equity"], 0)

    def test_super_elnino_compensation(self):
        """Verify end-to-end Super El Niño climatology compensation across factors and strategies."""
        # 1. Test ONI fetch and 2026 Super El Niño classification
        fetcher = MacroDataFetcher()
        enso_df = fetcher.fetch_enso_oni(start_date="2020-01-01", end_date="2026-12-31")
        self.assertIn("ONI", enso_df.columns)
        self.assertIn("Phase", enso_df.columns)
        
        # Verify 2026 exhibits Super El Niño (>= 2.0°C)
        oni_2026 = enso_df[enso_df.index.year == 2026]["ONI"]
        self.assertTrue((oni_2026 >= 2.0).any())
        self.assertIn("SUPER_EL_NINO", enso_df["Phase"].values)

        # 2. Test MacroWeatherFactor under Super El Niño
        macro = MacroWeatherFactor()
        live_p = self.market_data["LE=F"]["Close"]
        score_base = macro.compute_factor_score(
            drought_df=self.market_data["DROUGHT"],
            live_price=live_p,
            target_asset="LE=F",
            active_regime="neutral"
        )
        score_elnino = macro.compute_factor_score(
            drought_df=self.market_data["DROUGHT"],
            live_price=live_p,
            target_asset="LE=F",
            active_regime="super_elnino"
        )
        # Super El Niño heifer retention supply deficit should provide positive alpha relative to baseline
        self.assertGreater(score_elnino.mean(), score_base.mean())

        # Test Telemetry
        telemetry = MacroWeatherFactor.get_enso_telemetry(enso_df, active_regime="super_elnino")
        self.assertEqual(telemetry["phase"], "SUPER_EL_NINO")
        self.assertIn("RETENTION", telemetry["heifer_retention"])
        self.assertIn("BULLISH", telemetry["bovine_alpha_bias"])

        # 3. Test Seasonality Modulation under Super El Niño
        seas = BovineSeasonalityFactor()
        # In September (month 9), normal feeder seasonality is negative (-0.40),
        # but Super El Niño profile turns it positive (+0.15)
        dt_sep = pd.date_range("2026-09-01", "2026-09-10", freq="B")
        dummy_p = pd.Series(200.0, index=dt_sep)
        score_gf_base = seas.compute_factor_score(dummy_p, target_asset="GF=F", enso_regime="neutral")
        score_gf_elnino = seas.compute_factor_score(dummy_p, target_asset="GF=F", enso_regime="super_elnino")
        self.assertGreater(score_gf_elnino.iloc[0], score_gf_base.iloc[0])

        # 4. Test Crush Margin mud drag under Super El Niño
        crush = CattleCrushFactor()
        live = self.market_data["LE=F"]["Close"]
        feeder = self.market_data["GF=F"]["Close"]
        corn = self.market_data["ZC=F"]["Close"]
        metrics_base = crush.calculate_crush_metrics(live, feeder, corn, enso_regime="neutral")
        metrics_elnino = crush.calculate_crush_metrics(live, feeder, corn, enso_regime="super_elnino")
        # Overhead is $12/head higher under Super El Niño mud conditions -> margin is $12 lower
        margin_diff = metrics_base["CrushMargin_Head"].iloc[-1] - metrics_elnino["CrushMargin_Head"].iloc[-1]
        self.assertAlmostEqual(margin_diff, 12.0, places=2)

        # 5. Test Strategy and Risk Manager under Super El Niño
        strat_elnino = BovineQuantitativeStrategy(enso_regime="super_elnino", enable_ml=False)
        self.assertEqual(strat_elnino.factor_weights["macro_drought"], SUPER_ELNINO_FACTOR_WEIGHTS["macro_drought"])
        signals = strat_elnino.generate_signals(self.market_data, target_asset="LE=F")
        self.assertIn("composite_alpha", signals.columns)

        rm_elnino = BovineRiskManager(enso_regime="super_elnino")
        self.assertEqual(rm_elnino.atr_stop_mult, ENSO_CONFIG["atr_stop_loss_mult_elnino"])

    def test_live_macro_fetchers_offline_fallback(self):
        """Verify US Drought Monitor and USDA market telemetry fallback paths."""
        with tempfile.TemporaryDirectory() as tmpdir:
            fetcher = MacroDataFetcher(cache_dir=tmpdir)
            dr = fetcher.fetch_us_drought_monitor(start_date="2020-01-01", end_date="2024-01-01", use_live=False)
            self.assertIn("DroughtIndex", dr.columns)
            self.assertTrue((dr["DroughtIndex"] >= 5.0).all() and (dr["DroughtIndex"] <= 95.0).all())

            usda = fetcher.fetch_usda_market_telemetry(use_live=False)
            self.assertEqual(usda["source_status"], "BENCHMARK")
            self.assertGreater(usda["boxed_beef_choice"], usda["boxed_beef_select"])

    def test_multi_asset_portfolio_backtest_and_exports(self):
        """Verify multi-asset portfolio backtest, Kelly sizing, roll friction, and tear-sheet exports."""
        strat = BovineQuantitativeStrategy(enable_ml=False, use_supply_chain_modifier=True)
        syms = ["LE=F", "GF=F", "ZC=F", "HE=F"]
        sigs_map = {s: strat.generate_signals(self.market_data, target_asset=s) for s in syms}

        bt = BovineBacktester(initial_capital=100_000.0)
        res = bt.run_portfolio_backtest(
            self.market_data,
            sigs_map,
            use_kelly_sizing=True,
            apply_roll_yield=True,
        )
        self.assertIn("gross_leverage", res["equity_curve"].columns)
        self.assertGreater(res["roll_summary"]["roll_events"], 0)
        self.assertIn("sharpe_ratio", res["metrics"])

        html = PerformanceMetrics.export_tear_sheet_html(res["metrics"], res["monthly_table"], res["trades_df"], symbol="PORTFOLIO")
        self.assertIn("PROJECT MOO", html)
        csv_txt = PerformanceMetrics.export_trades_csv(res["trades_df"])
        self.assertIn("exit_reason", csv_txt)

    def test_ml_persistence_calibration_and_sweep(self):
        """Verify ML artifact persistence, OOS calibration curve, and horizon sensitivity sweep."""
        engine = BovineFactorEngine()
        factors_df = engine.compute_all_factors(self.market_data, target_asset="LE=F")
        target_df = self.market_data["LE=F"]

        ml_model = BovineMLAlphaModel(forward_horizon=5, train_window=300)
        feats, tgt = ml_model.build_features(target_df, factors_df)
        ml_model.walk_forward_train_predict(feats, tgt, step_size=100)

        rep = ml_model.get_signal_quality_report()
        self.assertGreater(rep["n_oos_samples"], 0)
        cal = ml_model.get_calibration_curve(n_bins=5)
        self.assertFalse(cal.empty)

        with tempfile.TemporaryDirectory() as tmpdir:
            saved_path = ml_model.save_artifact(symbol="LE=F", cache_dir=tmpdir)
            self.assertTrue(os.path.exists(saved_path))
            reloaded = BovineMLAlphaModel.load_artifact(symbol="LE=F", cache_dir=tmpdir)
            self.assertIsNotNone(reloaded)
            self.assertEqual(len(reloaded.feature_importances), len(ml_model.feature_importances))

        sweep_df = BovineMLAlphaModel.run_horizon_sensitivity_sweep(target_df, factors_df, horizons=[5, 10], train_window=300, step_size=150)
        self.assertEqual(len(sweep_df), 2)

    def test_black76_options_and_lrp_collar(self):
        """Verify Black-76 pricing, put-call parity, implied vol solver, and LRP/collar payoffs."""
        F, K, T, r, sigma = 190.0, 190.0, 0.5, 0.04, 0.20
        call = Black76OptionPricer.price_option(F, K, T, r, sigma, "call", "LE=F")
        put = Black76OptionPricer.price_option(F, K, T, r, sigma, "put", "LE=F")
        # At ATM F=K, Black-76 call price equals put price
        self.assertAlmostEqual(call["price"], put["price"], places=3)
        self.assertGreater(call["delta"], 0.0)
        self.assertLess(put["delta"], 0.0)

        iv = Black76OptionPricer.implied_volatility(put["price"], F, K, T, r, "put")
        self.assertAlmostEqual(iv, sigma, places=2)

        hedge = Black76OptionPricer.evaluate_lrp_collar_hedge(futures_price=190.0, volatility=0.20)
        self.assertFalse(hedge["payoff_curve"].empty)
        self.assertGreater(hedge["call_strike"], hedge["put_strike"])

    def test_supply_chain_alpha_alerts_and_broker(self):
        """Verify supply-chain alpha modifier, alert engine, margin status, and paper broker adapter."""
        engine = BovineFactorEngine()
        sc = engine.compute_supply_chain_modifier(live_price=188.5, corn_price_cents_bu=440.0)
        self.assertGreaterEqual(sc["supply_chain_modifier"], -0.25)
        self.assertLessEqual(sc["supply_chain_modifier"], 0.25)

        rm = BovineRiskManager()
        m_stat_ok = rm.calculate_portfolio_margin_status({"LE=F": 1, "GF=F": 1}, {"LE=F": 190.0, "GF=F": 260.0}, 100_000.0)
        self.assertGreater(m_stat_ok["total_initial_margin"], 0.0)
        self.assertTrue(m_stat_ok["within_leverage_limit"])
        m_stat_over = rm.calculate_portfolio_margin_status({"LE=F": 2, "GF=F": 1}, {"LE=F": 190.0, "GF=F": 260.0}, 100_000.0)
        self.assertFalse(m_stat_over["within_leverage_limit"])

        with tempfile.TemporaryDirectory() as tmpdir:
            alert_engine = BovineAlertEngine(log_file=os.path.join(tmpdir, "alerts.json"))
            alerts = alert_engine.evaluate_scan_alerts(
                {"LE=F": {"composite_alpha": 0.45, "kelly_fraction": 0.30, "signal_regime": "STRONG_LONG", "recommended_contracts": 3, "latest_price": 190.0}},
                current_drawdown=0.09,
            )
            types = {a["type"] for a in alerts}
            self.assertIn("SOFT_DRAWDOWN_LIMIT", types)
            self.assertIn("STRONG_ALPHA_SIGNAL", types)
            self.assertIn("KELLY_HIGH_CONVICTION", types)
            self.assertEqual(len(alert_engine.get_recent_alerts(10)), len(alerts))

        adapter = LocalPaperBrokerAdapter({"cash": 95_000.0, "equity": 100_000.0, "positions": {"LE=F": {"contracts": 1}}})
        fill = adapter.submit_order("LE=F", target_contracts=3, reference_price=190.0)
        self.assertEqual(fill["delta"], 2)
        self.assertEqual(fill["status"], "FILLED")

    def test_math_invariants_and_causality(self):
        """Verify Black-76 theta/parity, causal seasonality/IC, symmetric Kelly, and partial rebalance PnL."""
        # 1. Black-76 Put-Call Parity (ITM/OTM) and Theta finite-difference check
        F, K, T, r, sigma = 195.0, 180.0, 0.5, 0.04, 0.22
        call = Black76OptionPricer.price_option(F, K, T, r, sigma, "call", "LE=F")
        put = Black76OptionPricer.price_option(F, K, T, r, sigma, "put", "LE=F")
        expected_diff = np.exp(-r * T) * (F - K)
        self.assertAlmostEqual(call["price"] - put["price"], expected_diff, places=3)

        dt = 1.0 / 365.0
        call_next = Black76OptionPricer.price_option(F, K, T - dt, r, sigma, "call", "LE=F")
        fd_theta = call_next["price"] - call["price"]
        self.assertAlmostEqual(call["theta_daily"], fd_theta, places=3)

        # 2. Causal Seasonality & Causal IC Weighting (future price shock must not alter past scores)
        seas = BovineSeasonalityFactor()
        base_close = self.market_data["LE=F"]["Close"].copy()
        mod_close = base_close.copy()
        mod_close.iloc[-30:] = mod_close.iloc[-30:] * 1.8
        s1 = seas.compute_empirical_seasonality(base_close)
        s2 = seas.compute_empirical_seasonality(mod_close)
        self.assertTrue(np.allclose(s1.iloc[:-35].values, s2.iloc[:-35].values, atol=1e-9))

        eng = BovineFactorEngine()
        f_df = eng.compute_all_factors(self.market_data, target_asset="LE=F")
        ic1 = eng.compute_composite_alpha(f_df, use_ic_weighting=True, price_series=base_close)
        ic2 = eng.compute_composite_alpha(f_df, use_ic_weighting=True, price_series=mod_close)
        self.assertTrue(np.allclose(ic1.iloc[:-45].values, ic2.iloc[:-45].values, atol=1e-9))

        # 3. Symmetric Half-Kelly on strong negative alpha
        idx = pd.date_range("2024-01-01", periods=100, freq="B")
        alpha_bear = pd.Series(-0.6, index=idx)
        prices_bear = pd.Series(np.linspace(200.0, 170.0, 100), index=idx)
        kelly_bear = BovineQuantitativeStrategy._compute_kelly_fraction(alpha_bear, prices_bear)
        self.assertGreater(kelly_bear.iloc[-1], 0.0)

        # 4. Paper Trader partial scale-up & scale-down PnL conservation
        with tempfile.TemporaryDirectory() as tmpdir:
            pt = BovinePaperTrader(portfolio_file=os.path.join(tmpdir, "port.json"), initial_capital=100_000.0)
            pt.execute_rebalance({"LE=F": {"recommended_contracts": 2, "latest_price": 180.0, "stop_loss_price": 170.0, "take_profit_price": 200.0}})
            pt.execute_rebalance({"LE=F": {"recommended_contracts": 1, "latest_price": 190.0, "stop_loss_price": 170.0, "take_profit_price": 200.0}})
            # Realized 1 contract * ($190 - $180) * 400 = +$4,000 minus fees; remaining 1 contract entry stays 180.0
            self.assertEqual(pt.portfolio["positions"]["LE=F"]["contracts"], 1)
            self.assertAlmostEqual(pt.portfolio["positions"]["LE=F"]["entry_price"], 180.0, places=3)
            self.assertGreater(pt.portfolio["cash"], 103_900.0)


if __name__ == "__main__":
    unittest.main()
