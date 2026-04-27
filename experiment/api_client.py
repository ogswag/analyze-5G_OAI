import logging
import subprocess
import time
from typing import Optional

import requests
from requests.exceptions import RequestException

from config import DEFAULT_IFACE


def start_gnb(base_url: str) -> requests.Response:
	"""Запускает gNB через API."""
	payload = {"type_ul": "IDEAL", "rfsim": 1}
	try:
		response = requests.post(f"{base_url}/gnb/start", json=payload, timeout=40)
		response.raise_for_status()
		logging.info("gNB запущен: %s", response.json())
		time.sleep(5)
		return response
	except RequestException as e:
		raise RuntimeError(f"Не удалось запустить gNB: {e}")


def wait_for_interface(iface: str, timeout: int = 60) -> bool:
	"""Ждёт появления сетевого интерфейса."""
	start_time = time.time()
	logging.info("Ожидание интерфейса %s", iface)
	while time.time() - start_time < timeout:
		print(".", end="", flush=True)
		try:
			subprocess.run(["ip", "link", "show", iface], check=True, capture_output=True)
			print()
			logging.info("Интерфейс %s готов.", iface)
			return True
		except subprocess.CalledProcessError:
			time.sleep(1)
	logging.error("Интерфейс %s не появился за %d секунд.", iface, timeout)
	return False


def start_ue(base_url: str, iface: str = DEFAULT_IFACE, timeout: int = 60) -> requests.Response:
	"""Запускает UE и ждёт появления интерфейса."""
	try:
		response = requests.post(f"{base_url}/ue/start", json={}, timeout=40)
		response.raise_for_status()
		logging.info("UE запущен: %s", response.json())
		if wait_for_interface(iface, timeout):
			time.sleep(2)
			return response
		else:
			raise RuntimeError(f"Интерфейс {iface} не появился within {timeout} секунд.")
	except RequestException as e:
		raise RuntimeError(f"Не удалось запустить UE: {e}")


def stop_ue(base_url: str) -> Optional[requests.Response]:
	try:
		response = requests.post(f"{base_url}/ue/stop", json={}, timeout=40)
		response.raise_for_status()
		logging.info("UE остановлен: %s", response.json())
		return response
	except RequestException as e:
		logging.warning("Ошибка при остановке UE: %s", e)
		return None


def stop_gnb(base_url: str) -> Optional[requests.Response]:
	try:
		response = requests.post(f"{base_url}/gnb/stop", json={}, timeout=40)
		response.raise_for_status()
		logging.info("gNB остановлен: %s", response.json())
		return response
	except RequestException as e:
		logging.warning("Ошибка при остановке gNB: %s", e)
		return None


class GNBUEManager:
	"""Контекстный менеджер для жизненного цикла UE/gNB."""

	def __init__(self, base_url: str):
		self.base_url = base_url

	def __enter__(self):
		try:
			start_gnb(self.base_url)
			start_ue(self.base_url)
		except Exception:
			self._cleanup()
			raise
		return self

	def __exit__(self, exc_type, exc_val, exc_tb):
		self._cleanup()

	def _cleanup(self):
		stop_ue(self.base_url)
		stop_gnb(self.base_url)
