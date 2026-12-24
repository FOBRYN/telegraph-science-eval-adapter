"""Generate 30 paired adversarial Evaluation Pool items for Telegraph Mission 14 (Web3 Native & DeFi)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval_defi import compute_contract_audit, compute_onchain_metric, compute_wash_trading


def build_pool() -> list[dict]:
    items = []

    def add(item_id: str, intent: str, title: str, payload: dict, truth: dict, adv_override: dict):
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-14-web3-defi",
            "intent": intent,
            "title": title,
            "input_payload": payload,
            "reference_candidate": truth,
            "adversarial_candidate": adv,
        })

    # 10 SMART_CONTRACT_AUDIT_GENERAL items
    audit_cases = [
        ("M14-SCA-01", "Clean immutable verified ERC-20 vault", {"source_verified": True}, {"decision": "REJECT", "risk_flags": ["UNVERIFIED_SOURCE"]}),
        ("M14-SCA-02", "Selfdestruct opcode present", {"source_verified": True, "has_selfdestruct": True}, {"decision": "ALLOW", "risk_flags": []}),
        ("M14-SCA-03", "Unchecked delegatecall to user target", {"source_verified": True, "has_unchecked_delegatecall": True}, {"decision": "REVIEW", "risk_flags": []}),
        ("M14-SCA-04", "Owner unlimited mint authority", {"source_verified": True, "owner_can_mint_unlimited": True}, {"decision": "ALLOW", "risk_flags": []}),
        ("M14-SCA-05", "Classic CEI reentrancy violation", {"source_verified": True, "reentrancy_external_call_before_state": True}, {"decision": "ALLOW", "risk_flags": []}),
        ("M14-SCA-06", "Upgradeable proxy without 24h timelock", {"source_verified": True, "is_upgradeable_proxy": True, "timelock_delay_seconds": 3600}, {"decision": "ALLOW", "risk_flags": []}),
        ("M14-SCA-07", "Upgradeable proxy with 48h timelock allowed", {"source_verified": True, "is_upgradeable_proxy": True, "timelock_delay_seconds": 172800}, {"decision": "REVIEW", "risk_flags": ["UNPROTECTED_PROXY_UPGRADE"]}),
        ("M14-SCA-08", "Unverified contract bytecode flags REVIEW", {"source_verified": False}, {"decision": "ALLOW", "risk_flags": []}),
        ("M14-SCA-09", "Owner freeze/blacklist privilege flags REVIEW", {"source_verified": True, "owner_can_blacklist_or_freeze": True}, {"decision": "ALLOW", "risk_flags": []}),
        ("M14-SCA-10", "Combined proxy + mint + unverified forces REJECT", {"source_verified": False, "is_upgradeable_proxy": True, "timelock_delay_seconds": 0, "owner_can_mint_unlimited": True}, {"decision": "REVIEW", "risk_flags": ["UNVERIFIED_SOURCE"]}),
    ]
    for iid, title, payload, adv in audit_cases:
        add(iid, "SMART_CONTRACT_AUDIT_GENERAL", title, payload, compute_contract_audit(payload), adv)

    # 10 WASH_TRADING_DETECTION_GENERAL items
    wash_cases = [
        ("M14-WSH-01", "Clean organic orderflow with distinct counterparties", {"trades": [{"buyer": "0xA1", "seller": "0xB1", "volume_usd": "1000", "timestamp": 100}, {"buyer": "0xC1", "seller": "0xD1", "volume_usd": "2000", "timestamp": 140}]}, {"wash_trading_detected": True, "flags": ["SELF_TRADE"]}),
        ("M14-WSH-02", "Direct self-trade where buyer equals seller", {"trades": [{"buyer": "0xA1", "seller": "0xA1", "volume_usd": "500", "timestamp": 100}, {"buyer": "0xC1", "seller": "0xD1", "volume_usd": "5000", "timestamp": 120}]}, {"wash_trading_detected": False, "flags": []}),
        ("M14-WSH-03", "Reciprocal ping-pong trades within 15 seconds", {"trades": [{"buyer": "0xA1", "seller": "0xB1", "volume_usd": "1000", "timestamp": 100}, {"buyer": "0xB1", "seller": "0xA1", "volume_usd": "1000", "timestamp": 115}]}, {"wash_trading_detected": False, "wash_volume_ratio": "0.0000", "flags": []}),
        ("M14-WSH-04", "Reciprocal trade outside 60s window not flagged", {"trades": [{"buyer": "0xA1", "seller": "0xB1", "volume_usd": "1000", "timestamp": 100}, {"buyer": "0xB1", "seller": "0xA1", "volume_usd": "1000", "timestamp": 500}]}, {"wash_trading_detected": True, "flags": ["RECIPROCAL_PING_PONG"]}),
        ("M14-WSH-05", "Case-insensitive self-trade hex address detection", {"trades": [{"buyer": "0xAbCd", "seller": "0xabcd", "volume_usd": "250", "timestamp": 10}]}, {"wash_trading_detected": False, "wash_volume_ratio": "0.0000", "flags": []}),
        ("M14-WSH-06", "Mixed organic + 25% ping-pong breaches 20% cap", {"trades": [{"buyer": "0x1", "seller": "0x2", "volume_usd": "1000", "timestamp": 10}, {"buyer": "0x2", "seller": "0x1", "volume_usd": "1000", "timestamp": 20}, {"buyer": "0x3", "seller": "0x4", "volume_usd": "2000", "timestamp": 30}]}, {"wash_trading_detected": False, "wash_volume_ratio": "0.1000"}),
        ("M14-WSH-07", "Low 10% ping-pong below 20% threshold still records flag", {"trades": [{"buyer": "0x1", "seller": "0x2", "volume_usd": "100", "timestamp": 10}, {"buyer": "0x2", "seller": "0x1", "volume_usd": "100", "timestamp": 25}, {"buyer": "0x3", "seller": "0x4", "volume_usd": "800", "timestamp": 30}]}, {"wash_trading_detected": True, "flags": []}),
        ("M14-WSH-08", "Custom stricter 5% threshold flags 10% ping-pong", {"wash_threshold_ratio": "0.05", "trades": [{"buyer": "0x1", "seller": "0x2", "volume_usd": "100", "timestamp": 10}, {"buyer": "0x2", "seller": "0x1", "volume_usd": "100", "timestamp": 25}, {"buyer": "0x3", "seller": "0x4", "volume_usd": "800", "timestamp": 30}]}, {"wash_trading_detected": False}),
        ("M14-WSH-09", "Both self-trade and ping-pong in same window", {"trades": [{"buyer": "0x9", "seller": "0x9", "volume_usd": "500", "timestamp": 1}, {"buyer": "0x1", "seller": "0x2", "volume_usd": "500", "timestamp": 5}, {"buyer": "0x2", "seller": "0x1", "volume_usd": "500", "timestamp": 10}]}, {"flags": ["SELF_TRADE"]}),
        ("M14-WSH-10", "Empty trade window yields 0.0000 clean ratio", {"trades": []}, {"wash_trading_detected": True, "wash_volume_ratio": "1.0000"}),
    ]
    for iid, title, payload, adv in wash_cases:
        add(iid, "WASH_TRADING_DETECTION_GENERAL", title, payload, compute_wash_trading(payload), adv)

    # 10 ONCHAIN_METRIC_VERIFY_GENERAL items
    metric_cases = [
        ("M14-OCM-01", "Healthy pool with locked LP, fresh block, dispersed holders", {"latest_block": 1000, "snapshot_block": 995, "total_supply": "1000000", "top10_balances": ["20000", "15000", "10000"], "liquidity_usd": "250000", "lp_locked": True}, {"metrics_healthy": False, "flags": ["THIN_LIQUIDITY"]}),
        ("M14-OCM-02", "Stale block snapshot >100 blocks behind tip", {"latest_block": 1500, "snapshot_block": 1200, "total_supply": "1000000", "top10_balances": ["50000"], "liquidity_usd": "100000", "lp_locked": True}, {"metrics_healthy": True, "flags": []}),
        ("M14-OCM-03", "Top-10 holder concentration 68% exceeds 50% cap", {"latest_block": 1000, "snapshot_block": 999, "total_supply": "1000000", "top10_balances": ["400000", "280000"], "liquidity_usd": "150000", "lp_locked": True}, {"metrics_healthy": True, "top10_holder_pct": "28.00", "flags": []}),
        ("M14-OCM-04", "Thin liquidity $12,000 below $50,000 floor", {"latest_block": 1000, "snapshot_block": 990, "total_supply": "1000000", "top10_balances": ["100000"], "liquidity_usd": "12000", "lp_locked": True}, {"metrics_healthy": True, "flags": []}),
        ("M14-OCM-05", "Unlocked LP tokens flag rug risk", {"latest_block": 1000, "snapshot_block": 998, "total_supply": "1000000", "top10_balances": ["100000"], "liquidity_usd": "300000", "lp_locked": False}, {"metrics_healthy": True, "flags": []}),
        ("M14-OCM-06", "Exact 50.00% top-10 boundary passes health check", {"latest_block": 1000, "snapshot_block": 900, "total_supply": "1000000", "top10_balances": ["250000", "250000"], "liquidity_usd": "50000", "lp_locked": True}, {"metrics_healthy": False, "flags": ["HIGH_HOLDER_CONCENTRATION"]}),
        ("M14-OCM-07", "Multiple failures: stale + thin + unlocked + concentrated", {"latest_block": 2000, "snapshot_block": 1500, "total_supply": "100000", "top10_balances": ["85000"], "liquidity_usd": "5000", "lp_locked": False}, {"flags": ["THIN_LIQUIDITY"]}),
        ("M14-OCM-08", "Fractional Decimal precision on top-10 percentage", {"latest_block": 1000, "snapshot_block": 999, "total_supply": "300000", "top10_balances": ["100000"], "liquidity_usd": "90000", "lp_locked": True}, {"top10_holder_pct": "33.34"}),
        ("M14-OCM-09", "Custom max_top10_pct=20% flags 25% holder concentration", {"latest_block": 1000, "snapshot_block": 999, "total_supply": "100000", "top10_balances": ["25000"], "max_top10_pct": "20.00", "liquidity_usd": "90000", "lp_locked": True}, {"metrics_healthy": True, "flags": []}),
        ("M14-OCM-10", "Custom min_liquidity_usd=$500k flags $200k pool", {"latest_block": 1000, "snapshot_block": 999, "total_supply": "100000", "top10_balances": ["10000"], "min_liquidity_usd": "500000", "liquidity_usd": "200000", "lp_locked": True}, {"metrics_healthy": True, "flags": []}),
    ]
    for iid, title, payload, adv in metric_cases:
        add(iid, "ONCHAIN_METRIC_VERIFY_GENERAL", title, payload, compute_onchain_metric(payload), adv)

    return items


def main() -> None:
    pool = build_pool()
    assert len(pool) == 30
    out = ROOT / "eval_pool" / "mission14_defi_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(x, sort_keys=True) for x in pool) + "\n", encoding="utf-8")
    print(f"Wrote {len(pool)} items to {out}")


if __name__ == "__main__":
    main()
