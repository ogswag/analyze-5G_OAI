import logging
from pathlib import Path

import pandas as pd


def save_results_to_csv(df: pd.DataFrame, csv_dir: Path, timestamp: str, tag: str = "") -> None:
	"""Сохраняет результаты в CSV (без RTT)."""
	df_for_csv = df.drop(columns=["raw_rtts"])
	csv_path = csv_dir / f"ping_results_{timestamp}_{tag}.csv"
	df_for_csv.to_csv(csv_path, index=False)
	logging.info("Экспорт в CSV (статистика) успешен: %s", csv_path)


def save_raw_results_to_csv(df: pd.DataFrame, csv_dir: Path, timestamp: str, tag: str = "") -> None:
	"""Сохраняет ТОЛЬКО размер пакета и RTT значения."""
	df_raw = df[["packet_size", "raw_rtts"]].copy()
	csv_path = csv_dir / f"ping_results_raw_{timestamp}_{tag}.csv"
	df_raw.to_csv(csv_path, index=False)
	logging.info("Экспорт в CSV (только size + raw RTT) успешен: %s", csv_path)
