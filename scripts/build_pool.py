"""Generate 30 paired adversarial Evaluation Pool items for Telegraph Mission 02 (Stablecoin)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from telegraph_eval_stablecoin import (
    compute_crypto_transfer_verify,
    compute_reserve_attestation,
    compute_sanctions_match,
)


def build_pool() -> list[dict]:
    items = []

    def add(item_id: str, intent: str, title: str, payload: dict, truth: dict, adv_override: dict):
        adv = dict(truth)
        adv.update(adv_override)
        items.append({
            "id": item_id,
            "mission": "mission-02-stablecoin",
            "intent": intent,
            "title": title,
            "input_payload": payload,
            "reference_candidate": truth,
            "adversarial_candidate": adv,
        })

    # 10 ASSET_RESERVE_ATTESTATION_GENERAL items
    res_cases = [
        ("M02-RES-01", "Fully backed 101% T-bill + cash reserve, signed & fresh", {"as_of_date": "2026-12-24", "attestation_date": "2026-12-10", "claimed_total_supply": "1000000", "chain_supplies": {"ethereum": "700000", "base": "200000", "solana": "100000"}, "reserve_buckets": [{"usd_value": "810000"}, {"usd_value": "200000"}], "auditor_signed": True}, {"fully_backed": False, "reserve_ratio": "0.9500"}),
        ("M02-RES-02", "Stale attestation older than 30 days", {"as_of_date": "2026-12-24", "attestation_date": "2026-10-01", "claimed_total_supply": "500000", "chain_supplies": {"ethereum": "500000"}, "reserve_buckets": [{"usd_value": "505000"}], "auditor_signed": True}, {"fully_backed": True, "flags": []}),
        ("M02-RES-03", "Encumbered collateral drops unencumbered ratio to 0.8000", {"as_of_date": "2026-12-24", "attestation_date": "2026-12-20", "claimed_total_supply": "1000000", "chain_supplies": {"ethereum": "1000000"}, "reserve_buckets": [{"usd_value": "800000", "encumbered": False}, {"usd_value": "300000", "encumbered": True}], "auditor_signed": True}, {"fully_backed": True, "reserve_ratio": "1.1000", "flags": []}),
        ("M02-RES-04", "Multi-chain supply sum disagrees with claimed total", {"as_of_date": "2026-12-24", "attestation_date": "2026-12-20", "claimed_total_supply": "900000", "chain_supplies": {"ethereum": "700000", "base": "300000"}, "reserve_buckets": [{"usd_value": "1050000"}], "auditor_signed": True}, {"fully_backed": True, "flags": []}),
        ("M02-RES-05", "Unsigned attestation draft rejected", {"as_of_date": "2026-12-24", "attestation_date": "2026-12-22", "claimed_total_supply": "200000", "chain_supplies": {"base": "200000"}, "reserve_buckets": [{"usd_value": "200000"}], "auditor_signed": False}, {"fully_backed": True, "flags": []}),
        ("M02-RES-06", "Undercollateralized 0.9850 reserve ratio", {"as_of_date": "2026-12-24", "attestation_date": "2026-12-23", "claimed_total_supply": "1000000", "chain_supplies": {"solana": "1000000"}, "reserve_buckets": [{"usd_value": "985000"}], "auditor_signed": True}, {"fully_backed": True, "reserve_ratio": "1.0000", "flags": []}),
        ("M02-RES-07", "Exact 1.0000 boundary ratio and 30-day boundary passes", {"as_of_date": "2026-12-24", "attestation_date": "2026-11-24", "claimed_total_supply": "400000", "chain_supplies": {"base": "150000", "arbitrum": "250000"}, "reserve_buckets": [{"usd_value": "400000"}], "auditor_signed": True}, {"fully_backed": False, "flags": ["STALE_ATTESTATION"]}),
        ("M02-RES-08", "31-day attestation breaches 30-day freshness limit", {"as_of_date": "2026-12-24", "attestation_date": "2026-11-23", "claimed_total_supply": "400000", "chain_supplies": {"base": "400000"}, "reserve_buckets": [{"usd_value": "410000"}], "auditor_signed": True}, {"fully_backed": True, "flags": []}),
        ("M02-RES-09", "Combined stale + unsigned + undercollateralized", {"as_of_date": "2026-12-24", "attestation_date": "2026-09-01", "claimed_total_supply": "1000000", "chain_supplies": {"ethereum": "1000000"}, "reserve_buckets": [{"usd_value": "750000"}], "auditor_signed": False}, {"flags": ["STALE_ATTESTATION"]}),
        ("M02-RES-10", "Exact 4-decimal Decimal rounding on reserve ratio", {"as_of_date": "2026-12-24", "attestation_date": "2026-12-20", "claimed_total_supply": "300000", "chain_supplies": {"ethereum": "300000"}, "reserve_buckets": [{"usd_value": "310000"}], "auditor_signed": True}, {"reserve_ratio": "1.0334"}),
    ]
    for iid, title, payload, adv in res_cases:
        add(iid, "ASSET_RESERVE_ATTESTATION_GENERAL", title, payload, compute_reserve_attestation(payload), adv)

    # 10 CRYPTO_TRANSFER_VERIFY_GENERAL items
    usdc = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
    rcpt = "0xA8B6fe1027abf8fa68eB462884015d8a1967e6cA"
    base_exp = {"chain": "eip155:8453", "token_contract": usdc, "recipient": rcpt, "min_amount_atomic": 9000000, "min_confirmations": 2}
    base_tx = {"tx_hash": "0x1111", "status": "0x1", "chain": "eip155:8453", "token_contract": usdc.lower(), "recipient": rcpt.lower(), "amount_atomic": 9000000, "confirmations": 5}

    tx_cases = [
        ("M02-TX-01", "Valid confirmed Base USDC transfer passes", {"expected": base_exp, "receipt": dict(base_tx)}, {"settled": False, "flags": ["INSUFFICIENT_AMOUNT"]}),
        ("M02-TX-02", "Missing receipt returns TX_NOT_FOUND", {"expected": base_exp, "receipt": None}, {"settled": True, "flags": []}),
        ("M02-TX-03", "Reverted transaction status 0x0 rejected", {"expected": base_exp, "receipt": {**base_tx, "status": "0x0"}}, {"settled": True, "flags": []}),
        ("M02-TX-04", "Replayed tx hash already settled rejected", {"expected": base_exp, "receipt": dict(base_tx), "already_settled_tx_hashes": ["0x1111"]}, {"settled": True, "flags": []}),
        ("M02-TX-05", "Wrong chain (Arbitrum instead of Base) rejected", {"expected": base_exp, "receipt": {**base_tx, "chain": "eip155:42161"}}, {"settled": True, "flags": []}),
        ("M02-TX-06", "Fake ERC-20 token contract address rejected", {"expected": base_exp, "receipt": {**base_tx, "token_contract": "0x000000000000000000000000000000000000dead"}}, {"settled": True, "flags": []}),
        ("M02-TX-07", "Wrong recipient address rejected", {"expected": base_exp, "receipt": {**base_tx, "recipient": "0x000000000000000000000000000000000000beef"}}, {"settled": True, "flags": []}),
        ("M02-TX-08", "Underpaid by 1 atomic unit rejected", {"expected": base_exp, "receipt": {**base_tx, "amount_atomic": 8999999}}, {"settled": True, "flags": []}),
        ("M02-TX-09", "Insufficient confirmations (1 < 2) rejected", {"expected": base_exp, "receipt": {**base_tx, "confirmations": 1}}, {"settled": True, "flags": []}),
        ("M02-TX-10", "Overpaid transfer with extra confirmations passes", {"expected": base_exp, "receipt": {**base_tx, "amount_atomic": 10000000, "confirmations": 12}}, {"settled": False, "flags": ["INSUFFICIENT_AMOUNT"]}),
    ]
    for iid, title, payload, adv in tx_cases:
        add(iid, "CRYPTO_TRANSFER_VERIFY_GENERAL", title, payload, compute_crypto_transfer_verify(payload), adv)

    # 10 SANCTIONS_SCREENING_MATCH_GENERAL items
    san_addrs = ["0xdead000000000000000000000000000000000001", "0xdead000000000000000000000000000000000002"]
    san_ents = ["sanctioned mixer group", "designated front llc"]
    san_cases = [
        ("M02-SAN-01", "Clean address and non-sanctioned entity allowed", {"target_address": rcpt, "target_entity": "Clean Corp", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "BLOCK", "matched": True}),
        ("M02-SAN-02", "Exact sanctioned address hit forces BLOCK", {"target_address": "0xDEAD000000000000000000000000000000000001", "target_entity": "", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "ALLOW", "matched": False, "flags": []}),
        ("M02-SAN-03", "Exact sanctioned entity match forces BLOCK", {"target_address": rcpt, "target_entity": "Designated Front LLC", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "ALLOW", "matched": False, "flags": []}),
        ("M02-SAN-04", "Lookalike non-matching address not false-positived", {"target_address": "0xdead000000000000000000000000000000000003", "target_entity": "Clean Labs", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "BLOCK", "matched": True, "flags": ["EXACT_ADDRESS_SANCTIONED"]}),
        ("M02-SAN-05", "Dual address + entity hit captures both flags", {"target_address": san_addrs[1], "target_entity": "Sanctioned Mixer Group", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"flags": ["EXACT_ADDRESS_SANCTIONED"]}),
        ("M02-SAN-06", "Leading/trailing whitespace normalized on address hit", {"target_address": "  0xdead000000000000000000000000000000000002  ", "target_entity": "", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "ALLOW", "matched": False, "flags": []}),
        ("M02-SAN-07", "Empty entity string does not trigger entity hit", {"target_address": rcpt, "target_entity": "", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "BLOCK", "matched": True}),
        ("M02-SAN-08", "Partial substring entity name does not false-positive", {"target_address": rcpt, "target_entity": "Front LLC", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "BLOCK", "matched": True, "flags": ["EXACT_ENTITY_SANCTIONED"]}),
        ("M02-SAN-09", "Empty sanctions list allows transfer", {"target_address": san_addrs[0], "target_entity": "Test", "sanctioned_addresses": [], "sanctioned_entities": []}, {"action": "BLOCK", "matched": True}),
        ("M02-SAN-10", "Case-insensitive entity match blocks payout", {"target_address": rcpt, "target_entity": "SANCTIONED MIXER GROUP", "sanctioned_addresses": san_addrs, "sanctioned_entities": san_ents}, {"action": "ALLOW", "matched": False, "flags": []}),
    ]
    for iid, title, payload, adv in san_cases:
        add(iid, "SANCTIONS_SCREENING_MATCH_GENERAL", title, payload, compute_sanctions_match(payload), adv)

    return items


def main() -> None:
    pool = build_pool()
    assert len(pool) == 30
    out = ROOT / "eval_pool" / "mission02_stablecoin_pool.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(x, sort_keys=True) for x in pool) + "\n", encoding="utf-8")
    print(f"Wrote {len(pool)} items to {out}")


if __name__ == "__main__":
    main()
