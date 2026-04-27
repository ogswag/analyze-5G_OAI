#!/usr/bin/env python3
import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from config import ExperimentConfig
from run_experiment import run_payload_size_experiment
from data_io import save_results_to_csv, save_raw_results_to_csv
from api_client import stop_ue, stop_gnb


def setup_logging(log_file: Path) -> None:
	"""Настраивает логирование в консоль и файл."""
	logging.basicConfig(
		level=logging.INFO,
		format="%(asctime)s - %(levelname)s - %(message)s",
		handlers=[logging.FileHandler(log_file, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
	)


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(description="RTT MEASUREMENT ON A 5G EMULATOR")
	parser.add_argument("--host", default="192.168.70.135", help="Target host IP (local emulator)")
	parser.add_argument("--output-dir", type=Path, default=Path("."), help="Base directory for outputs")
	parser.add_argument("--base-url", default="http://localhost:5000", help="API Base URL")
	parser.add_argument("--interval", type=float, default=0.01, help="Interval between packets")
	parser.add_argument("--pcount", type=int, default=500, help="Number of packets")
	parser.add_argument("--pbdrop", type=int, default=0, help="Number of first packets to drop")
	parser.add_argument("--pedrop", type=int, default=0, help="Number of last packets to drop")
	parser.add_argument("--tag", type=str, default="", help="Add an additional tag to the output filenames")
	return parser.parse_args()

def main():
	args = parse_args()

	# --- Инициализация конфигурации ---
	config = ExperimentConfig(
		target_host=args.host,
		packet_count=args.pcount,
		output_dir=args.output_dir,
		base_url=args.base_url,
		pbdrop=args.pbdrop,
		pedrop=args.pedrop,
		tag=args.tag,
	)
	config.prepare_output_dirs()

	safe_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
	log_file_path = config.logs_dir / f"ping_log_{safe_timestamp}_{config.tag}.txt"

	setup_logging(log_file_path)
	logging.info("Конфигурация эксперимента: %s", config)

	try:
		results = run_payload_size_experiment(config)

		if not results:
			logging.warning("Результаты не получены. Выход.")
			return

		df = pd.DataFrame(results)

		save_results_to_csv(df, config.csv_dir, safe_timestamp, tag=config.tag)
		save_raw_results_to_csv(df, config.csv_dir, safe_timestamp, tag=config.tag)

	except Exception as e:
		logging.exception("Критическая ошибка в main: %s", e)
	finally:
		logging.info("Выполнение финальной очистки...")
		stop_ue(config.base_url)
		stop_gnb(config.base_url)
		logging.info("Лог сохранён в %s", log_file_path)


if __name__ == "__main__":
	main()
