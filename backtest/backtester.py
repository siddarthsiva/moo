"""
Bovine Quantitative Backtesting Engine.
Executes event-driven futures simulation with contract multipliers, point values,
slippage, commission, volatility targeting, dynamic ATR stops, and trailing exits.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple

from config import COMMODITY_SPECS, CommoditySpec, RISK_CONFIG
from execution.risk_manager import BovineRiskManager, PositionRiskState
from factors.technical import BovineTechnicalFactors
from backtest.metrics import PerformanceMetrics


class BovineBacktester:
    """High-fidelity backtesting engine for cattle futures and spreads."""

    def __init__(
        self,
        initial_capital: float = 100_000.0,
        risk_config: Optional[Dict] = None
    ):
        self.initial_capital = initial_capital
        self.risk_cfg = risk_config if risk_config is not None else RISK_CONFIG.copy()
        self.risk_manager = BovineRiskManager(self.risk_cfg)

    # Bi-monthly CME Livestock & Grain Roll Months
    ROLL_MONTHS = {2, 4, 6, 8, 10, 12}

    def run_backtest(
        self,
        market_data: Dict[str, pd.DataFrame],
        signals_df: pd.DataFrame,
        target_symbol: str = "LE=F",
        use_kelly_sizing: bool = False,
        apply_roll_yield: bool = False,
        roll_cost_bps: float = 12.0,
    ) -> Dict[str, Any]:
        """
        Runs the backtest simulation over aligned market data and trading signals.
        Supports optional Half-Kelly conviction scaling and bi-monthly CME futures roll friction.
        """
        if target_symbol not in market_data:
            raise ValueError(f"Symbol {target_symbol} missing from market data.")

        df = market_data[target_symbol]
        spec: CommoditySpec = COMMODITY_SPECS.get(target_symbol, COMMODITY_SPECS["LE=F"])
        multiplier = spec.point_value

        # Calculate ATR and Volatility series
        atr_series = BovineTechnicalFactors.calculate_atr(df, period=14).fillna(2.0)
        vol_series = BovineTechnicalFactors.calculate_garman_klass_vol(df, window=20).fillna(0.16)

        # Simulation State
        cash = self.initial_capital
        current_contracts = 0
        entry_price = 0.0
        current_pos_state: Optional[PositionRiskState] = None

        dates = df.index.intersection(signals_df.index)
        equity_records = []
        trades_log = []

        slippage_pct = self.risk_cfg.get("slippage_bps", 2.5) / 10000.0
        commission_per_contract = self.risk_cfg.get("commission_per_contract", 2.50)
        roll_pct = roll_cost_bps / 10000.0
        total_roll_cost = 0.0
        roll_events = 0
        last_roll_ym = None

        for i, dt in enumerate(dates):
            bar_open = float(df.loc[dt, "Open"])
            bar_high = float(df.loc[dt, "High"])
            bar_low = float(df.loc[dt, "Low"])
            bar_close = float(df.loc[dt, "Close"])
            current_atr = float(atr_series.loc[dt])
            current_vol = float(vol_series.loc[dt])

            target_weight = float(signals_df.loc[dt, "target_weight"])
            kelly_val = float(signals_df.loc[dt, "kelly_fraction"]) if "kelly_fraction" in signals_df.columns else None

            # Optional bi-monthly CME contract roll friction on open positions
            bar_roll_cost = 0.0
            if apply_roll_yield and current_contracts != 0:
                ym = (dt.year, dt.month)
                if dt.month in self.ROLL_MONTHS and dt.day <= 5 and last_roll_ym != ym:
                    last_roll_ym = ym
                    bar_roll_cost = abs(current_contracts) * bar_close * multiplier * roll_pct + abs(current_contracts) * commission_per_contract
                    cash -= bar_roll_cost
                    total_roll_cost += bar_roll_cost
                    roll_events += 1

            # 1. Update Portfolio Equity
            if current_contracts != 0 and current_pos_state is not None:
                unrealized_pnl = current_contracts * (bar_close - entry_price) * multiplier
            else:
                unrealized_pnl = 0.0

            total_equity = cash + unrealized_pnl

            # Calculate current running drawdown
            prev_peak = max([r["equity"] for r in equity_records]) if equity_records else self.initial_capital
            running_peak = max(prev_peak, total_equity)
            curr_drawdown = max(0.0, (running_peak - total_equity) / (running_peak + 1e-6))

            # 2. Check Stop Loss / Take Profit / Trailing Exits on open position
            exit_triggered = False
            exit_reason = ""
            exit_price = bar_close

            if current_contracts != 0 and current_pos_state is not None:
                # Conservative intraday check: test adverse excursion first (Low for long, High for short),
                # then favorable excursion (High for long, Low for short) for take-profit / trailing ratchet.
                adverse_px = bar_low if current_contracts > 0 else bar_high
                favorable_px = bar_high if current_contracts > 0 else bar_low
                should_exit, reason, stop_p = self.risk_manager.update_trailing_stops(
                    current_pos_state, adverse_px, current_atr
                )
                if not should_exit:
                    should_exit, reason, stop_p = self.risk_manager.update_trailing_stops(
                        current_pos_state, favorable_px, current_atr
                    )

                if should_exit:
                    exit_triggered = True
                    exit_reason = reason
                    # Apply slippage on exit
                    exit_slip = stop_p * (1.0 - slippage_pct) if current_contracts > 0 else stop_p * (1.0 + slippage_pct)
                    exit_price = exit_slip

                    # Realize Trade PnL
                    trade_pnl = current_contracts * (exit_price - entry_price) * multiplier
                    comm = abs(current_contracts) * commission_per_contract
                    net_trade_pnl = trade_pnl - comm

                    cash += net_trade_pnl
                    total_equity = cash

                    trades_log.append({
                        "entry_date": current_pos_state.symbol, # stored entry date in symbol temporarily or metadata
                        "exit_date": dt.strftime("%Y-%m-%d"),
                        "symbol": target_symbol,
                        "side": "LONG" if current_contracts > 0 else "SHORT",
                        "contracts": abs(current_contracts),
                        "entry_price": round(entry_price, 3),
                        "exit_price": round(exit_price, 3),
                        "pnl": round(net_trade_pnl, 2),
                        "commission": round(comm, 2),
                        "exit_reason": exit_reason
                    })

                    current_contracts = 0
                    current_pos_state = None
                    unrealized_pnl = 0.0

            # 3. Position Sizing & Rebalancing
            if not exit_triggered:
                ideal_contracts = self.risk_manager.calculate_position_size(
                    symbol=target_symbol,
                    price=bar_close,
                    asset_volatility=current_vol,
                    portfolio_equity=total_equity,
                    current_drawdown=curr_drawdown,
                    target_weight=target_weight,
                    kelly_fraction=kelly_val,
                    use_kelly_sizing=use_kelly_sizing,
                )

                # If position needs to change
                if ideal_contracts != current_contracts:
                    same_direction = (current_contracts != 0 and ideal_contracts * current_contracts > 0)

                    # Full close or direction reversal
                    if current_contracts != 0 and not same_direction:
                        close_slip = bar_close * (1.0 - slippage_pct) if current_contracts > 0 else bar_close * (1.0 + slippage_pct)
                        trade_pnl = current_contracts * (close_slip - entry_price) * multiplier
                        comm = abs(current_contracts) * commission_per_contract
                        net_trade_pnl = trade_pnl - comm
                        cash += net_trade_pnl

                        trades_log.append({
                            "entry_date": str(current_pos_state.symbol) if current_pos_state else "",
                            "exit_date": dt.strftime("%Y-%m-%d"),
                            "symbol": target_symbol,
                            "side": "LONG" if current_contracts > 0 else "SHORT",
                            "contracts": abs(current_contracts),
                            "entry_price": round(entry_price, 3),
                            "exit_price": round(close_slip, 3),
                            "pnl": round(net_trade_pnl, 2),
                            "commission": round(comm, 2),
                            "exit_reason": "SIGNAL_REBALANCE"
                        })

                        current_contracts = 0
                        current_pos_state = None

                    # Same-direction scale-down: only close delta contracts
                    if same_direction and abs(ideal_contracts) < abs(current_contracts):
                        closed_qty = current_contracts - ideal_contracts
                        close_slip = bar_close * (1.0 - slippage_pct) if closed_qty > 0 else bar_close * (1.0 + slippage_pct)
                        trade_pnl = closed_qty * (close_slip - entry_price) * multiplier
                        comm = abs(closed_qty) * commission_per_contract
                        net_trade_pnl = trade_pnl - comm
                        cash += net_trade_pnl
                        trades_log.append({
                            "entry_date": str(current_pos_state.symbol) if current_pos_state else "",
                            "exit_date": dt.strftime("%Y-%m-%d"),
                            "symbol": target_symbol,
                            "side": "LONG" if closed_qty > 0 else "SHORT",
                            "contracts": abs(closed_qty),
                            "entry_price": round(entry_price, 3),
                            "exit_price": round(close_slip, 3),
                            "pnl": round(net_trade_pnl, 2),
                            "commission": round(comm, 2),
                            "exit_reason": "SCALE_DOWN"
                        })
                        current_contracts = ideal_contracts
                        if current_pos_state is not None:
                            current_pos_state.position_units = ideal_contracts

                    # Open new position or same-direction scale-up: only trade delta contracts
                    elif ideal_contracts != 0:
                        added_qty = ideal_contracts - current_contracts
                        entry_slip = bar_close * (1.0 + slippage_pct) if added_qty > 0 else bar_close * (1.0 - slippage_pct)
                        if current_contracts != 0:
                            entry_price = (
                                (abs(current_contracts) * entry_price) + (abs(added_qty) * entry_slip)
                            ) / abs(ideal_contracts)
                        else:
                            entry_price = entry_slip
                        current_contracts = ideal_contracts
                        comm = abs(added_qty) * commission_per_contract
                        cash -= comm

                        if current_contracts > 0:
                            sl = entry_price - (self.risk_manager.atr_stop_mult * current_atr)
                            tp = entry_price + (self.risk_manager.atr_tp_mult * current_atr)
                        else:
                            sl = entry_price + (self.risk_manager.atr_stop_mult * current_atr)
                            tp = entry_price - (self.risk_manager.atr_tp_mult * current_atr)

                        current_pos_state = PositionRiskState(
                            symbol=current_pos_state.symbol if (same_direction and current_pos_state) else dt.strftime("%Y-%m-%d"),
                            entry_price=entry_price,
                            current_price=bar_close,
                            position_units=current_contracts,
                            stop_loss_price=sl,
                            take_profit_price=tp,
                            trailing_high_water=entry_price,
                            atr_at_entry=current_atr,
                            unrealized_pnl=0.0
                        )

            # Recompute total equity at close of bar
            if current_contracts != 0:
                unrealized_pnl = current_contracts * (bar_close - entry_price) * multiplier
            else:
                unrealized_pnl = 0.0

            total_equity = cash + unrealized_pnl

            equity_records.append({
                "date": dt,
                "equity": total_equity,
                "cash": cash,
                "unrealized_pnl": unrealized_pnl,
                "contracts": current_contracts,
                "close_price": bar_close,
                "target_weight": target_weight
            })

        # Assemble Output DataFrames
        equity_df = pd.DataFrame(equity_records).set_index("date")
        trades_df = pd.DataFrame(trades_log)

        # Benchmark Buy & Hold Equity (1 Contract equivalent or 100% buy and hold)
        bnh_returns = df.loc[dates, "Close"].pct_change().fillna(0.0)
        bnh_equity = self.initial_capital * (1.0 + bnh_returns).cumprod()
        equity_df["benchmark_bnh"] = bnh_equity

        # Compute Institutional Performance Metrics
        metrics = PerformanceMetrics.calculate_tear_sheet(
            equity_series=equity_df["equity"],
            trades_df=trades_df,
            risk_free_rate=0.03
        )

        monthly_table = PerformanceMetrics.generate_monthly_table(equity_df["equity"])

        return {
            "equity_curve": equity_df,
            "trades_df": trades_df,
            "metrics": metrics,
            "monthly_table": monthly_table,
            "target_symbol": target_symbol,
            "roll_summary": {
                "apply_roll_yield": apply_roll_yield,
                "roll_events": roll_events,
                "total_roll_cost_usd": round(total_roll_cost, 2),
            },
        }

    def run_portfolio_backtest(
        self,
        market_data: Dict[str, pd.DataFrame],
        signals_by_symbol: Dict[str, pd.DataFrame],
        allocation_weights: Optional[Dict[str, float]] = None,
        use_kelly_sizing: bool = False,
        apply_roll_yield: bool = True,
        roll_cost_bps: float = 12.0,
    ) -> Dict[str, Any]:
        """
        Event-driven multi-asset portfolio backtest sharing a unified cash & margin pool.
        Enforces aggregate portfolio leverage limits (2.5x) and models bi-monthly CME rolls.
        """
        symbols = [s for s in signals_by_symbol if s in market_data and not market_data[s].empty]
        if not symbols:
            raise ValueError("No valid symbols provided for multi-asset portfolio backtest.")

        if allocation_weights is None:
            allocation_weights = {s: 1.0 / len(symbols) for s in symbols}

        # Common calendar across all portfolio assets
        common_dates = market_data[symbols[0]].index.intersection(signals_by_symbol[symbols[0]].index)
        for s in symbols[1:]:
            common_dates = common_dates.intersection(market_data[s].index).intersection(signals_by_symbol[s].index)
        common_dates = common_dates.sort_values()

        atr_map = {s: BovineTechnicalFactors.calculate_atr(market_data[s], 14).fillna(2.0) for s in symbols}
        vol_map = {s: BovineTechnicalFactors.calculate_garman_klass_vol(market_data[s], 20).fillna(0.16) for s in symbols}

        cash = self.initial_capital
        positions: Dict[str, int] = {s: 0 for s in symbols}
        entry_prices: Dict[str, float] = {s: 0.0 for s in symbols}
        pos_states: Dict[str, Optional[PositionRiskState]] = {s: None for s in symbols}
        last_roll_ym: Dict[str, Optional[Tuple[int, int]]] = {s: None for s in symbols}

        slippage_pct = self.risk_cfg.get("slippage_bps", 2.5) / 10000.0
        comm_per_contract = self.risk_cfg.get("commission_per_contract", 2.50)
        roll_pct = roll_cost_bps / 10000.0
        total_roll_cost = 0.0
        roll_events = 0

        equity_records = []
        trades_log = []
        running_peak = self.initial_capital

        for dt in common_dates:
            prices_today = {s: float(market_data[s].loc[dt, "Close"]) for s in symbols}

            # 1. Bi-monthly roll cost on open contracts
            if apply_roll_yield:
                ym = (dt.year, dt.month)
                for s in symbols:
                    qty = positions[s]
                    if qty != 0 and dt.month in self.ROLL_MONTHS and dt.day <= 5 and last_roll_ym[s] != ym:
                        last_roll_ym[s] = ym
                        mult = COMMODITY_SPECS.get(s, COMMODITY_SPECS["LE=F"]).point_value
                        rc = abs(qty) * prices_today[s] * mult * roll_pct + abs(qty) * comm_per_contract
                        cash -= rc
                        total_roll_cost += rc
                        roll_events += 1

            # 2. Check stop-loss / take-profit / trailing exits per leg
            exited_today = set()
            for s in symbols:
                qty = positions[s]
                st_pos = pos_states[s]
                if qty == 0 or st_pos is None:
                    continue
                mult = COMMODITY_SPECS.get(s, COMMODITY_SPECS["LE=F"]).point_value
                bar_low = float(market_data[s].loc[dt, "Low"])
                bar_high = float(market_data[s].loc[dt, "High"])
                adverse_px = bar_low if qty > 0 else bar_high
                favorable_px = bar_high if qty > 0 else bar_low
                leg_atr = float(atr_map[s].loc[dt])
                should_exit, reason, stop_p = self.risk_manager.update_trailing_stops(
                    st_pos, adverse_px, leg_atr
                )
                if not should_exit:
                    should_exit, reason, stop_p = self.risk_manager.update_trailing_stops(
                        st_pos, favorable_px, leg_atr
                    )
                if should_exit:
                    exit_slip = stop_p * (1.0 - slippage_pct) if qty > 0 else stop_p * (1.0 + slippage_pct)
                    pnl = qty * (exit_slip - entry_prices[s]) * mult
                    comm = abs(qty) * comm_per_contract
                    net_pnl = pnl - comm
                    cash += net_pnl
                    trades_log.append({
                        "entry_date": st_pos.symbol,
                        "exit_date": dt.strftime("%Y-%m-%d"),
                        "symbol": s,
                        "side": "LONG" if qty > 0 else "SHORT",
                        "contracts": abs(qty),
                        "entry_price": round(entry_prices[s], 3),
                        "exit_price": round(exit_slip, 3),
                        "pnl": round(net_pnl, 2),
                        "commission": round(comm, 2),
                        "exit_reason": reason,
                    })
                    positions[s] = 0
                    entry_prices[s] = 0.0
                    pos_states[s] = None
                    exited_today.add(s)

            # 3. Compute current portfolio equity & drawdown
            unrealized_total = sum(
                positions[s] * (prices_today[s] - entry_prices[s]) * COMMODITY_SPECS.get(s, COMMODITY_SPECS["LE=F"]).point_value
                for s in symbols if positions[s] != 0
            )
            total_equity = cash + unrealized_total
            running_peak = max(running_peak, total_equity)
            curr_dd = max(0.0, (running_peak - total_equity) / (running_peak + 1e-6))

            # 4. Target sizing across symbols with portfolio-level leverage cap
            desired_contracts: Dict[str, int] = {}
            for s in symbols:
                if s in exited_today:
                    desired_contracts[s] = 0
                    continue
                sig_row = signals_by_symbol[s].loc[dt]
                tw = float(sig_row["target_weight"]) * float(allocation_weights.get(s, 1.0))
                kf = float(sig_row["kelly_fraction"]) if "kelly_fraction" in signals_by_symbol[s].columns else None
                desired_contracts[s] = self.risk_manager.calculate_position_size(
                    symbol=s,
                    price=prices_today[s],
                    asset_volatility=float(vol_map[s].loc[dt]),
                    portfolio_equity=total_equity,
                    current_drawdown=curr_dd,
                    target_weight=tw,
                    kelly_fraction=kf,
                    use_kelly_sizing=use_kelly_sizing,
                )

            # Enforce aggregate portfolio leverage cap across all open legs
            margin_check = self.risk_manager.calculate_portfolio_margin_status(desired_contracts, prices_today, total_equity)
            if margin_check["gross_leverage"] > self.risk_manager.max_leverage and margin_check["gross_leverage"] > 0:
                scale = self.risk_manager.max_leverage / margin_check["gross_leverage"]
                desired_contracts = {s: int(np.sign(q) * np.floor(abs(q) * scale)) for s, q in desired_contracts.items()}

            # 5. Execute rebalance deltas
            for s in symbols:
                ideal = desired_contracts[s]
                curr = positions[s]
                if ideal == curr:
                    continue
                mult = COMMODITY_SPECS.get(s, COMMODITY_SPECS["LE=F"]).point_value
                px = prices_today[s]
                atr_val = float(atr_map[s].loc[dt])

                same_dir = (curr != 0 and ideal * curr > 0)

                if curr != 0 and not same_dir:
                    close_slip = px * (1.0 - slippage_pct) if curr > 0 else px * (1.0 + slippage_pct)
                    pnl = curr * (close_slip - entry_prices[s]) * mult
                    comm = abs(curr) * comm_per_contract
                    net_pnl = pnl - comm
                    cash += net_pnl
                    trades_log.append({
                        "entry_date": pos_states[s].symbol if pos_states[s] else "",
                        "exit_date": dt.strftime("%Y-%m-%d"),
                        "symbol": s,
                        "side": "LONG" if curr > 0 else "SHORT",
                        "contracts": abs(curr),
                        "entry_price": round(entry_prices[s], 3),
                        "exit_price": round(close_slip, 3),
                        "pnl": round(net_pnl, 2),
                        "commission": round(comm, 2),
                        "exit_reason": "PORTFOLIO_REBALANCE",
                    })
                    positions[s] = 0
                    pos_states[s] = None
                    curr = 0

                if same_dir and abs(ideal) < abs(curr):
                    closed_qty = curr - ideal
                    close_slip = px * (1.0 - slippage_pct) if closed_qty > 0 else px * (1.0 + slippage_pct)
                    pnl = closed_qty * (close_slip - entry_prices[s]) * mult
                    comm = abs(closed_qty) * comm_per_contract
                    net_pnl = pnl - comm
                    cash += net_pnl
                    trades_log.append({
                        "entry_date": pos_states[s].symbol if pos_states[s] else "",
                        "exit_date": dt.strftime("%Y-%m-%d"),
                        "symbol": s,
                        "side": "LONG" if closed_qty > 0 else "SHORT",
                        "contracts": abs(closed_qty),
                        "entry_price": round(entry_prices[s], 3),
                        "exit_price": round(close_slip, 3),
                        "pnl": round(net_pnl, 2),
                        "commission": round(comm, 2),
                        "exit_reason": "PORTFOLIO_SCALE_DOWN",
                    })
                    positions[s] = ideal
                    if pos_states[s] is not None:
                        pos_states[s].position_units = ideal
                elif ideal != 0:
                    added_qty = ideal - curr
                    entry_slip = px * (1.0 + slippage_pct) if added_qty > 0 else px * (1.0 - slippage_pct)
                    if curr != 0:
                        entry_prices[s] = ((abs(curr) * entry_prices[s]) + (abs(added_qty) * entry_slip)) / abs(ideal)
                    else:
                        entry_prices[s] = entry_slip
                    positions[s] = ideal
                    cash -= abs(added_qty) * comm_per_contract
                    sl = entry_prices[s] - (self.risk_manager.atr_stop_mult * atr_val) if ideal > 0 else entry_prices[s] + (self.risk_manager.atr_stop_mult * atr_val)
                    tp = entry_prices[s] + (self.risk_manager.atr_tp_mult * atr_val) if ideal > 0 else entry_prices[s] - (self.risk_manager.atr_tp_mult * atr_val)
                    pos_states[s] = PositionRiskState(
                        symbol=pos_states[s].symbol if (same_dir and pos_states[s]) else dt.strftime("%Y-%m-%d"),
                        entry_price=entry_prices[s],
                        current_price=px,
                        position_units=ideal,
                        stop_loss_price=sl,
                        take_profit_price=tp,
                        trailing_high_water=entry_prices[s],
                        atr_at_entry=atr_val,
                        unrealized_pnl=0.0,
                    )

            unrealized_end = sum(
                positions[s] * (prices_today[s] - entry_prices[s]) * COMMODITY_SPECS.get(s, COMMODITY_SPECS["LE=F"]).point_value
                for s in symbols if positions[s] != 0
            )
            eq_end = cash + unrealized_end
            m_stat = self.risk_manager.calculate_portfolio_margin_status(positions, prices_today, eq_end)
            equity_records.append({
                "date": dt,
                "equity": eq_end,
                "cash": cash,
                "unrealized_pnl": unrealized_end,
                "gross_leverage": m_stat["gross_leverage"],
                "margin_utilization_pct": m_stat["margin_utilization_pct"],
            })

        equity_df = pd.DataFrame(equity_records).set_index("date")
        trades_df = pd.DataFrame(trades_log)

        # Equal-weighted benchmark across portfolio symbols
        bnh_rets = pd.DataFrame({
            s: market_data[s].loc[common_dates, "Close"].pct_change().fillna(0.0) * float(allocation_weights.get(s, 1.0 / len(symbols)))
            for s in symbols
        }).sum(axis=1)
        equity_df["benchmark_bnh"] = self.initial_capital * (1.0 + bnh_rets).cumprod()

        metrics = PerformanceMetrics.calculate_tear_sheet(equity_df["equity"], trades_df, risk_free_rate=0.03)
        monthly_table = PerformanceMetrics.generate_monthly_table(equity_df["equity"])

        return {
            "equity_curve": equity_df,
            "trades_df": trades_df,
            "metrics": metrics,
            "monthly_table": monthly_table,
            "symbols": symbols,
            "roll_summary": {
                "apply_roll_yield": apply_roll_yield,
                "roll_events": roll_events,
                "total_roll_cost_usd": round(total_roll_cost, 2),
            },
        }
