"""
Execution Broker Adapter Interface for Project MOO.
Provides a uniform order-routing interface across the local JSON paper ledger
and an optional Interactive Brokers (ib_insync) CME futures adapter.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List, Optional

from config import COMMODITY_SPECS


class ExecutionBrokerAdapter(ABC):
    """Abstract broker execution interface."""

    @abstractmethod
    def get_account_summary(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def get_positions(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    def submit_order(self, symbol: str, target_contracts: int, reference_price: float) -> Dict[str, Any]:
        pass


class LocalPaperBrokerAdapter(ExecutionBrokerAdapter):
    """In-memory / JSON-backed local paper execution adapter."""

    def __init__(self, portfolio_state: Dict[str, Any]):
        self.portfolio_state = portfolio_state

    def get_account_summary(self) -> Dict[str, Any]:
        return {
            "broker": "LOCAL_PAPER_SIM",
            "cash": self.portfolio_state.get("cash", 0.0),
            "equity": self.portfolio_state.get("equity", 0.0),
        }

    def get_positions(self) -> Dict[str, Any]:
        return self.portfolio_state.get("positions", {})

    def submit_order(self, symbol: str, target_contracts: int, reference_price: float) -> Dict[str, Any]:
        curr = self.portfolio_state.get("positions", {}).get(symbol, {}).get("contracts", 0)
        return {
            "broker": "LOCAL_PAPER_SIM",
            "symbol": symbol,
            "target_contracts": target_contracts,
            "delta": target_contracts - curr,
            "filled_price": reference_price,
            "status": "FILLED",
            "timestamp": datetime.now().isoformat(),
        }


class IBKRExecutionAdapter(ExecutionBrokerAdapter):
    """
    Optional Interactive Brokers (ib_insync) CME/CBOT futures adapter.
    Requires ib_insync installed and TWS / IB Gateway running locally.
    """

    CME_SYMBOL_MAP = {
        "LE=F": ("LE", "CME", "USD"),
        "GF=F": ("GF", "CME", "USD"),
        "ZC=F": ("ZC", "CBOT", "USD"),
        "ZM=F": ("ZM", "CBOT", "USD"),
        "HE=F": ("HE", "CME", "USD"),
        "DC=F": ("DC", "CME", "USD"),
        "CL=F": ("CL", "NYMEX", "USD"),
    }

    def __init__(self, host: str = "127.0.0.1", port: int = 7497, client_id: int = 42):
        self.host = host
        self.port = port
        self.client_id = client_id
        self.ib = None

    def connect(self) -> bool:
        try:
            from ib_insync import IB
            self.ib = IB()
            self.ib.connect(self.host, self.port, clientId=self.client_id, timeout=3)
            return self.ib.isConnected()
        except Exception as exc:
            raise ConnectionError(
                f"IBKR connection unavailable ({self.host}:{self.port}). "
                f"Ensure ib_insync is installed and TWS/IB Gateway is running. Detail: {exc}"
            )

    def get_account_summary(self) -> Dict[str, Any]:
        if self.ib is None or not self.ib.isConnected():
            return {"broker": "IBKR_DISCONNECTED", "connected": False}
        vals = {v.tag: float(v.value) for v in self.ib.accountSummary() if v.tag in ("NetLiquidation", "TotalCashValue")}
        return {"broker": "IBKR_TWS", "connected": True, **vals}

    def get_positions(self) -> Dict[str, Any]:
        if self.ib is None or not self.ib.isConnected():
            return {}
        return {p.contract.symbol: {"contracts": int(p.position), "avg_cost": float(p.avgCost)} for p in self.ib.positions()}

    def submit_order(self, symbol: str, target_contracts: int, reference_price: float) -> Dict[str, Any]:
        if self.ib is None or not self.ib.isConnected():
            raise ConnectionError("IBKR client is not connected.")
        from ib_insync import ContFuture, MarketOrder
        root, exch, curr = self.CME_SYMBOL_MAP.get(symbol, (symbol.replace("=F", ""), "CME", "USD"))
        contract = ContFuture(root, exch, currency=curr)
        self.ib.qualifyContracts(contract)
        curr_pos = self.get_positions().get(root, {}).get("contracts", 0)
        delta = target_contracts - curr_pos
        if delta == 0:
            return {"broker": "IBKR_TWS", "symbol": symbol, "delta": 0, "status": "EQUILIBRIUM"}
        action = "BUY" if delta > 0 else "SELL"
        order = MarketOrder(action, abs(delta))
        trade = self.ib.placeOrder(contract, order)
        return {
            "broker": "IBKR_TWS",
            "symbol": symbol,
            "action": action,
            "delta": delta,
            "target_contracts": target_contracts,
            "order_id": trade.order.orderId,
            "status": trade.orderStatus.status,
            "timestamp": datetime.now().isoformat(),
        }
