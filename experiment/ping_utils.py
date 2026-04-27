import logging
import re
import statistics
import subprocess
from typing import Optional, Dict, Any

from config import DEFAULT_IFACE, ExperimentConfig


def ping_with_size(
	host: str,
	packet_size: int,
	interval: float = 1.0,
	packet_count: int = 500,
	iface: str = DEFAULT_IFACE,
	pbdrop: int = 0,
	pedrop: int = 0,
) -> Optional[Dict[str, Any]]:
	cmd = ["ping", "-c", str(packet_count), "-s", str(packet_size), "-i", str(interval), "-W", "5", host, "-I", iface]

	try:
		result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
		if result.returncode != 0:
			logging.error("Ошибка ping при размере %d: %s", packet_size, result.stderr)
			return None

		output = result.stdout
		rtt_pattern = r"icmp_seq=\d+.*time[=<](\d+\.?\d*)\s*ms"
		rtts = [float(x) for x in re.findall(rtt_pattern, output)]

		# Отбрасываем RTT
		pedrop = len(rtts) - pedrop
		rtts = rtts[pbdrop:pedrop]

		if not rtts:
			logging.warning("Не удалось извлечь RTT для размера %d (после среза)", packet_size)
			return None

		loss_pattern = r"(\d+)% packet loss"
		loss_match = re.search(loss_pattern, output)
		packet_loss = float(loss_match.group(1)) if loss_match else 0.0

		return {
			"packet_size": packet_size,
			"total_size": packet_size + 28,
			"packet_count": len(rtts),
			"min": min(rtts),
			"max": max(rtts),
			"mean": statistics.mean(rtts),
			"median": statistics.median(rtts),
			"stdev": statistics.stdev(rtts) if len(rtts) > 1 else 0.0,
			"packet_loss": packet_loss,
			"raw_rtts": rtts,
		}
	except subprocess.TimeoutExpired:
		logging.error("Timeout при размере %d", packet_size)
		return None
	except Exception as e:
		logging.exception("Исключение при размере %d: %s", packet_size, e)
		return None
