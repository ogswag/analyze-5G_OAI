import logging
from typing import List, Dict, Any

from config import ExperimentConfig
from api_client import GNBUEManager
from ping_utils import ping_with_size


def run_payload_size_experiment(config: ExperimentConfig) -> List[Dict[str, Any]]:
	"""Запускает серию экспериментов для разных размеров пакетов."""
	logging.info("Пингуем хост: %s", config.target_host)
	logging.info("Размеры пакетов: %s", config.payload_sizes)
	logging.info("Интервал: %s, Количество пакетов: %s", config.interval, config.packet_count)
	if config.pbdrop:
		logging.info(f"Отбрасываем из начала {config.pbdrop} пакетов")
	if config.pedrop:
		logging.info(f"Отбрасываем с конца {config.pedrop} пакетов")
	logging.info("=" * 80)

	results = []
	for size in config.payload_sizes:
		try:
			with GNBUEManager(config.base_url):
				logging.info(f"\n--- Размер: {size} байт (общий: {size + 28} байт) ---")
				result = ping_with_size(
					host=config.target_host,
					packet_size=size,
					interval=config.interval,
					packet_count=config.packet_count,
					pbdrop=config.pbdrop,
					pedrop=config.pedrop,
				)
				if result:
					results.append(result)
					logging.info(
						"\tRTT: min=%.3fms, mean=%.3fms, max=%.3fms, stdev=%.3fms",
						result["min"],
						result["mean"],
						result["max"],
						result["stdev"],
					)
					logging.info("\tПотери: %s%%", result["packet_loss"])
				else:
					logging.warning("Нет результатов для размера %d", size)
		except KeyboardInterrupt:
			logging.info("\nЭксперимент прерван пользователем.")
			break
		except Exception as e:
			logging.exception("Эксперимент неудачен для размера %d: %s", size, e)
			break
	return results
