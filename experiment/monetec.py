#!/usr/bin/env python3
"""
┌────────────────────────────────────────────────────────────────────┐
│ MoNeTec — 8-run one-way delay experiment over OAI 5G rfsim         │
│ Runs 1-4:  DL (host → UE), slot config n=1..4                      │
│ Runs 5-8:  UL (UE  → host), slot config n=1..4                     │
│ IAT sampled from empirical distribution (../iat_distribution.json) │
│ Output: 8 mean one-way delays [ms]                                 │
└────────────────────────────────────────────────────────────────────┘
"""

import json, logging, re, socket, struct, subprocess, sys, threading, time
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).parent))
from api_client import GNBUEManager
from config import DEFAULT_IFACE

# ── Params ────────────────────────────────────────────────────────
API = "http://localhost:5000"
TARGET_HOST = "192.168.70.135"  # host IP reachable from UE (same as existing experiments)
PORT = 9999
N_PKTS = 10_000
RX_TIMEOUT = 5.0  # seconds to wait after last expected packet
IAT_JSON = Path(__file__).parent / "iat_distribution.json"


# ── IAT distribution ──────────────────────────────────────────────


def load_iat():
	d = json.load(open(IAT_JSON))
	centers = np.array(d["centers_ms"]) / 1000.0
	probs = np.array(d["probs"])
	probs /= probs.sum()
	return centers, probs


def sample_iats(centers, probs, n):
	return np.random.choice(centers, size=n, p=probs)


# ── Network helpers ───────────────────────────────────────────────


def get_ue_ip(iface=DEFAULT_IFACE):
	out = subprocess.check_output(["ip", "-4", "addr", "show", iface], text=True)
	m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", out)
	if not m:
		raise RuntimeError(f"No IPv4 on {iface}")
	return m.group(1)


def configure_gnb(n):
	requests.post(
		f"{API}/gnb/config",
		json={
			"band": 78,
			"bandwidth": 20,
			"scs": 1,
			"dl_UL_TransmissionPeriodicity": 10,
			"nrofDownlinkSlots": 14 + n,
			"nrofUplinkSlots": 5 - n,
			"nrofDownlinkSymbols": 4,
			"nrofUplinkSymbols": 4,
		},
		timeout=10,
	)


# ── Traffic generator with one-way delay measurement ─────────────


def run_traffic(direction: str, n_packets: int, iats_s: np.ndarray):
	"""
	Sends UDP datagrams with embedded perf_counter timestamp.
	Receiver (same process, different thread) measures t_recv - t_send.

	DL: host→ue_ip  (packet traverses 5G DL stack)
	UL: ue_ip→host  (packet traverses 5G UL stack)

	Returns (mean_delay_ms, n_lost).
	"""
	ue_ip = get_ue_ip()

	if direction == "DL":
		tx_bind = ("", 0)
		tx_addr = (ue_ip, PORT)
		rx_bind = (ue_ip, PORT)
	else:
		tx_bind = (ue_ip, 0)
		tx_addr = (TARGET_HOST, PORT)
		rx_bind = (TARGET_HOST, PORT)

	delays = []
	rx_done = threading.Event()

	rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
	rx.bind(rx_bind)
	rx.settimeout(RX_TIMEOUT)

	def receiver():
		while len(delays) < n_packets:
			try:
				data, _ = rx.recvfrom(64)
				t_recv = time.perf_counter()
				(t_send,) = struct.unpack("d", data[:8])
				delays.append(t_recv - t_send)
			except socket.timeout:
				break
		rx.close()
		rx_done.set()

	threading.Thread(target=receiver, daemon=True).start()
	time.sleep(0.2)  # ensure receiver is bound before first send

	tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	tx.bind(tx_bind)

	t0 = time.perf_counter()
	cum = np.cumsum(iats_s)
	for i in range(n_packets):
		slack = t0 + cum[i] - time.perf_counter()
		if slack > 0:
			time.sleep(slack)
		tx.sendto(struct.pack("d", time.perf_counter()), tx_addr)

	tx.close()
	rx_done.wait(timeout=RX_TIMEOUT + 1)

	mean_ms = float(np.mean(delays)) * 1000 if delays else float("nan")
	return mean_ms, n_packets - len(delays)


# ── Experiment ────────────────────────────────────────────────────


def main():
	logging.basicConfig(
		level=logging.INFO,
		format="%(asctime)s %(levelname)s %(message)s",
		handlers=[logging.StreamHandler(sys.stdout)],
	)

	centers, probs = load_iat()
	means = []

	for direction in ("DL", "UL"):
		for n in range(1, 5):
			run_idx = len(means) + 1
			logging.info("── Run %d/8 | %s | n=%d ──", run_idx, direction, n)

			configure_gnb(n)
			with GNBUEManager(API):
				iats = sample_iats(centers, probs, N_PKTS)
				m, n_lost = run_traffic(direction, N_PKTS, iats)

			means.append(m)
			logging.info("  mean=%.3f ms  lost=%d/%d", m, n_lost, N_PKTS)

	print("\n" + "=" * 42)
	print(f"{'Run':<5} {'Dir':<5} {'n':<4} {'Mean, ms':>10}")
	print("-" * 26)
	for i, m in enumerate(means):
		print(f"{i + 1:<5} {'DL' if i < 4 else 'UL':<5} {(i % 4) + 1:<4} {m:>10.3f}")
	print("\nRaw [ms]:", [round(m, 3) for m in means])


if __name__ == "__main__":
	main()
