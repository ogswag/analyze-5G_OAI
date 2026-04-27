from dataclasses import dataclass, field
from pathlib import Path
from typing import List

DEFAULT_IFACE = "oaitun_ue1"


@dataclass
class ExperimentConfig:
	base_url: str = "http://localhost:5000"
	target_host: str = "192.168.70.135"
	output_dir: Path = field(default_factory=lambda: Path("."))
	interval: float = 0.01
	packet_count: int = 700
	pbdrop: int = 0
	pedrop: int = 0
	tag: str = ""
	payload_sizes: List[int] = field(
		default_factory=lambda: [
			56,
			229,
			458,
			687,
			916,
			1145,
			1374,
			1603,
			1832,
			2061,
			2290,
			2519,
			2748,
			2977,
			3206,
			3435,
			3664,
			3893,
			4000,
		]
	)

	def prepare_output_dirs(self) -> None:
		(self.output_dir / "logs").mkdir(parents=True, exist_ok=True)
		(self.output_dir / "results_csv").mkdir(parents=True, exist_ok=True)

	@property
	def logs_dir(self) -> Path:
		return self.output_dir / "logs"

	@property
	def csv_dir(self) -> Path:
		return self.output_dir / "results_csv"
