"""
Black-76 Commodity Futures Options & Livestock Risk Protection (LRP) Hedging Engine.
Models CME Live Cattle (LE=F) & Feeder Cattle (GF=F) options Greeks, implied volatility,
and feedlot collar / LRP floor margin protection payoffs.
"""

import math
from typing import Dict, Any, Optional
import numpy as np
import pandas as pd

from config import COMMODITY_SPECS


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


class Black76OptionPricer:
    """Black-76 futures option pricer, Greeks calculator, and LRP/collar hedge analyzer."""

    @staticmethod
    def price_option(
        futures_price: float,
        strike: float,
        time_to_expiry_years: float,
        risk_free_rate: float = 0.04,
        volatility: float = 0.18,
        option_type: str = "put",
        symbol: str = "LE=F",
    ) -> Dict[str, float]:
        """
        Computes Black-76 futures option price and analytical Greeks.
        Prices are in $/cwt (cents/lb), and contract_value is scaled by CME point_value.
        """
        F = max(float(futures_price), 1e-6)
        K = max(float(strike), 1e-6)
        T = max(float(time_to_expiry_years), 1e-5)
        r = float(risk_free_rate)
        sigma = max(float(volatility), 1e-4)
        is_call = option_type.lower().startswith("c")

        sqrt_t = math.sqrt(T)
        d1 = (math.log(F / K) + 0.5 * sigma * sigma * T) / (sigma * sqrt_t)
        d2 = d1 - sigma * sqrt_t
        disc = math.exp(-r * T)

        if is_call:
            price = disc * (F * _norm_cdf(d1) - K * _norm_cdf(d2))
            delta = disc * _norm_cdf(d1)
        else:
            price = disc * (K * _norm_cdf(-d2) - F * _norm_cdf(-d1))
            delta = -disc * _norm_cdf(-d1)

        pdf_d1 = _norm_pdf(d1)
        gamma = disc * pdf_d1 / (F * sigma * sqrt_t)
        vega = disc * F * pdf_d1 * sqrt_t * 0.01  # per 1% vol change
        # Black-76 dV/dt = -e^{-rT} F n(d1) sigma / (2 sqrt(T)) + r * V
        theta_annual = -disc * (F * pdf_d1 * sigma) / (2.0 * sqrt_t) + r * price
        theta_daily = theta_annual / 365.0

        mult = COMMODITY_SPECS.get(symbol, COMMODITY_SPECS["LE=F"]).point_value
        return {
            "price": round(price, 4),
            "contract_value_usd": round(price * mult, 2),
            "delta": round(delta, 4),
            "gamma": round(gamma, 5),
            "vega_1pct": round(vega, 4),
            "theta_daily": round(theta_daily, 4),
            "d1": round(d1, 4),
            "d2": round(d2, 4),
        }

    @classmethod
    def implied_volatility(
        cls,
        market_price: float,
        futures_price: float,
        strike: float,
        time_to_expiry_years: float,
        risk_free_rate: float = 0.04,
        option_type: str = "put",
    ) -> float:
        """Solves for Black-76 implied volatility via bisection."""
        disc = math.exp(-risk_free_rate * max(time_to_expiry_years, 1e-5))
        intrinsic = disc * max(futures_price - strike, 0.0) if option_type.lower().startswith("c") else disc * max(strike - futures_price, 0.0)
        if market_price <= intrinsic + 1e-6:
            return 0.01
        lo, hi = 0.01, 2.50
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            p = cls.price_option(futures_price, strike, time_to_expiry_years, risk_free_rate, mid, option_type)["price"]
            if p < market_price:
                lo = mid
            else:
                hi = mid
        return round(0.5 * (lo + hi), 4)

    @classmethod
    def evaluate_lrp_collar_hedge(
        cls,
        futures_price: float,
        volatility: float = 0.18,
        days_to_expiry: int = 120,
        put_coverage_pct: float = 0.95,
        call_cap_pct: float = 1.07,
        lrp_subsidy_pct: float = 0.35,
        symbol: str = "LE=F",
        risk_free_rate: float = 0.04,
    ) -> Dict[str, Any]:
        """
        Models USDA Livestock Risk Protection (LRP) subsidized put floor vs CME zero-cost collar
        for commercial feedlot hedging across terminal price scenarios.
        """
        T = max(days_to_expiry, 1) / 365.0
        K_put = round(futures_price * put_coverage_pct, 2)
        K_call = round(futures_price * call_cap_pct, 2)

        put_res = cls.price_option(futures_price, K_put, T, risk_free_rate, volatility, "put", symbol)
        call_res = cls.price_option(futures_price, K_call, T, risk_free_rate, volatility, "call", symbol)

        lrp_net_cost = round(put_res["price"] * (1.0 - lrp_subsidy_pct), 4)
        collar_net_cost = round(put_res["price"] - call_res["price"], 4)

        grid = np.linspace(futures_price * 0.75, futures_price * 1.25, 41)
        rows = []
        for s_t in grid:
            unhedged = s_t - futures_price
            lrp_hedged = (max(s_t, K_put) - futures_price) - lrp_net_cost
            collar_hedged = (min(max(s_t, K_put), K_call) - futures_price) - collar_net_cost
            rows.append({
                "Terminal_Price": round(float(s_t), 2),
                "Unhedged_PnL_cwt": round(float(unhedged), 2),
                "LRP_Floor_PnL_cwt": round(float(lrp_hedged), 2),
                "Collar_PnL_cwt": round(float(collar_hedged), 2),
            })

        return {
            "futures_price": round(futures_price, 2),
            "put_strike": K_put,
            "call_strike": K_call,
            "put_premium_cwt": put_res["price"],
            "call_premium_cwt": call_res["price"],
            "lrp_net_premium_cwt": lrp_net_cost,
            "collar_net_premium_cwt": collar_net_cost,
            "put_delta": put_res["delta"],
            "call_delta": call_res["delta"],
            "payoff_curve": pd.DataFrame(rows),
        }
