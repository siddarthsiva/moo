"""
Alerting & Circuit-Breaker Notification Engine for Project MOO.
Monitors alpha regime transitions, high-conviction Kelly edges, and drawdown circuit breakers,
with optional JSON webhook dispatch (Discord/Slack/custom) and persistent local alert logging.
"""

import os
import json
import requests
from datetime import datetime
from typing import Dict, Any, List, Optional

from config import DATA_DIR, RISK_CONFIG


class BovineAlertEngine:
    """Evaluates signal/risk alerts and dispatches optional webhooks."""

    def __init__(
        self,
        webhook_url: Optional[str] = None,
        log_file: str = os.path.join(DATA_DIR, "alerts_log.json"),
    ):
        self.webhook_url = webhook_url or os.environ.get("MOO_ALERT_WEBHOOK_URL")
        self.log_file = log_file

    def evaluate_scan_alerts(
        self,
        scan_results: Dict[str, Any],
        current_drawdown: float = 0.0,
        alpha_threshold: float = 0.35,
        kelly_threshold: float = 0.25,
    ) -> List[Dict[str, Any]]:
        """Generates structured alerts from live scan signals and portfolio drawdown state."""
        alerts: List[Dict[str, Any]] = []
        now = datetime.now().isoformat()

        soft_dd = RISK_CONFIG.get("max_drawdown_soft_limit", 0.08)
        hard_dd = RISK_CONFIG.get("max_drawdown_hard_circuit", 0.15)
        if current_drawdown >= hard_dd:
            alerts.append({
                "timestamp": now,
                "severity": "CRITICAL",
                "type": "HARD_CIRCUIT_BREAKER",
                "symbol": "PORTFOLIO",
                "message": f"Hard drawdown limit breached ({current_drawdown*100:.2f}% >= {hard_dd*100:.0f}%). Liquidate to cash.",
            })
        elif current_drawdown >= soft_dd:
            alerts.append({
                "timestamp": now,
                "severity": "WARNING",
                "type": "SOFT_DRAWDOWN_LIMIT",
                "symbol": "PORTFOLIO",
                "message": f"Soft drawdown limit reached ({current_drawdown*100:.2f}% >= {soft_dd*100:.0f}%). Position sizing halved.",
            })

        for sym, res in scan_results.items():
            alpha = float(res.get("composite_alpha", 0.0))
            kelly = float(res.get("kelly_fraction", 0.0))
            if abs(alpha) >= alpha_threshold:
                alerts.append({
                    "timestamp": now,
                    "severity": "HIGH",
                    "type": "STRONG_ALPHA_SIGNAL",
                    "symbol": sym,
                    "message": (
                        f"{sym} {res.get('signal_regime', 'SIGNAL')} | Alpha={alpha:+.3f} "
                        f"| Size={res.get('recommended_contracts', 0)} @ ${res.get('latest_price', 0):.2f}"
                    ),
                })
            if kelly >= kelly_threshold:
                alerts.append({
                    "timestamp": now,
                    "severity": "INFO",
                    "type": "KELLY_HIGH_CONVICTION",
                    "symbol": sym,
                    "message": f"{sym} Half-Kelly allocation edge elevated at {kelly*100:.1f}%.",
                })

        if alerts:
            self._append_log(alerts)
        return alerts

    def dispatch_webhook(self, alerts: List[Dict[str, Any]]) -> bool:
        """Posts alerts to configured Discord/Slack/generic webhook URL. Returns True on success."""
        if not self.webhook_url or not alerts:
            return False
        lines = [f"[{a['severity']}] {a['type']} ({a['symbol']}): {a['message']}" for a in alerts]
        payload = {
            "content": "**PROJECT MOO // BOVINE QUANT ALERT**\n" + "\n".join(lines),
            "text": "PROJECT MOO // BOVINE QUANT ALERT\n" + "\n".join(lines),
            "alerts": alerts,
        }
        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            return 200 <= resp.status_code < 300
        except Exception:
            return False

    def _append_log(self, new_alerts: List[Dict[str, Any]], max_entries: int = 200) -> None:
        existing: List[Dict[str, Any]] = []
        if os.path.exists(self.log_file):
            try:
                with open(self.log_file, "r") as f:
                    existing = json.load(f)
            except Exception:
                existing = []
        existing.extend(new_alerts)
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        with open(self.log_file, "w") as f:
            json.dump(existing[-max_entries:], f, indent=2)

    def get_recent_alerts(self, limit: int = 20) -> List[Dict[str, Any]]:
        if not os.path.exists(self.log_file):
            return []
        try:
            with open(self.log_file, "r") as f:
                data = json.load(f)
            return list(reversed(data[-limit:]))
        except Exception:
            return []
