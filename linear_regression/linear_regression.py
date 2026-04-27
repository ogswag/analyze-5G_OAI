#!/usr/bin/env python3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from pathlib import Path

X_COL = "packet_size"
Y_COL = "mean"


def load_data(filepath: str) -> pd.DataFrame:
	"""Загрузка и валидация CSV данных."""
	path = Path(filepath)
	if not path.exists():
		raise FileNotFoundError(f"Файл не найден: {filepath}")

	df = pd.read_csv(path)
	required_cols = {X_COL, Y_COL}
	if not required_cols.issubset(df.columns):
		raise ValueError(f"Отсутствуют колонки: {required_cols - set(df.columns)}")

	# Удаление строк с пропусками
	df = df.dropna(subset=[X_COL, Y_COL])
	return df


def fit_regression(X: np.ndarray, y: np.ndarray) -> tuple:
	"""Обучение модели и расчёт метрик."""
	model = LinearRegression().fit(X, y)
	y_pred = model.predict(X)

	metrics = {
		"slope": model.coef_[0],
		"intercept": model.intercept_,
		"mae": mean_absolute_error(y, y_pred),
		"rmse": np.sqrt(mean_squared_error(y, y_pred)),
		"r2": r2_score(y, y_pred),
	}
	return model, metrics


def plot_results(FILE: str, df: pd.DataFrame, model: LinearRegression, metrics: dict) -> None:
	"""Построение и сохранение графика."""
	sns.set_theme(style="whitegrid")
	sns.set_context("paper", font_scale=1.5)
	fig, ax = plt.subplots(figsize=(10, 6))
	ax.set_xlim(10, df["packet_size"].iloc[-1] + df["packet_size"].iloc[-1] * 0.03)
	ax.set_ylim(-1, df["mean"].iloc[-1] + 15)

	colors = sns.color_palette("Paired")  # returns a list of RGB tuples
	ax.scatter(df[X_COL], df[Y_COL], color=colors[1], s=60, label="Средняя задержка")

	# Линия регрессии
	x_line = np.linspace(df[X_COL].min(), df[X_COL].max(), 100).reshape(-1, 1)
	ax.plot(x_line, model.predict(x_line), color=colors[0], linewidth=2, label="Линейная аппроксимация")

	## Текст с метриками
	# textstr = (
	#     f"y = {metrics['slope']:.4f}x + {metrics['intercept']:.2f}\n"
	#     f"MAE: {metrics['mae']:.3f} мс\nRMSE: {metrics['rmse']:.3f} мс\n"
	#     f"R²: {metrics['r2']:.4f}"
	# )
	# ax.text(
	#     0.02,
	#     0.98,
	#     textstr,
	#     transform=ax.transAxes,
	#     fontsize=12,
	#     verticalalignment="top",
	#     bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.3),
	# )

	ax.plot(
		df["packet_size"],
		df["mean"] + 3 * df["stdev"],
		linestyle="--",
		linewidth=2,
		label="среднее + 3σ",
		color=colors[7],
	)
	ax.plot(
		df["packet_size"],
		df["mean"] - 3 * df["stdev"],
		linestyle="--",
		linewidth=2,
		label="среднее - 3σ",
		color=colors[3],
	)
	ax.set_xlabel("Размер пакета (байт)")
	ax.set_ylabel("Средняя задержка (мс)")
	ax.legend()

	plt.tight_layout()
	for END in [".png", ".pdf"]:
		OUTPUT = FILE + END
		plt.savefig(OUTPUT, dpi=300, bbox_inches="tight")
		print(f"График сохранён в: {OUTPUT}")
	plt.close()


def main():
	try:
		csv_fnames = [f.stem for f in Path(".").glob("*.csv")]
		for FILE in csv_fnames:
			INPUT = FILE + ".csv"
			df = load_data(INPUT)
			X = df[[X_COL]].values
			Y = df[Y_COL].values

			model, metrics = fit_regression(X, Y)
			plot_results(FILE=FILE, df=df, model=model, metrics=metrics)

			with open(FILE + ".txt", "w", encoding="utf-8") as f:
				f.write(f"Результаты регрессии ({len(df)} точек) файла {FILE}.csv\n")
				f.write("-" * 25 + "\n")
				f.write(f"Наклон (β₁): {metrics['slope']:.6f} мс/байт\n")
				f.write(f"Свободный член (β₀): {metrics['intercept']:.2f} мс\n")
				f.write(f"Средняя абсолютная ошибка (MAE): {metrics['mae']:.3f} мс\n")
				f.write(f"Среднеквадратичная ошибка (RMSE): {metrics['rmse']:.3f} мс\n")

			# Консольный вывод для отчёта
			print(f"Результаты регрессии ({len(df)} точек) файла {FILE}.csv")
			print("-" * 25)
			print(f"Наклон (β₁): {metrics['slope']:.6f} мс/байт")
			print(f"Свободный член (β₀): {metrics['intercept']:.2f} мс")
			print(f"Средняя абсолютная ошибка (MAE): {metrics['mae']:.3f} мс")
			print(f"Среднеквадратичная ошибка (RMSE): {metrics['rmse']:.3f} мс")
			print("-" * 25)
			print(f"\n\nОтчёт сохранён в файл {FILE}.txt")

	except Exception as e:
		print(f"Ошибка: {e}")


if __name__ == "__main__":
	main()
