from pathlib import Path

csv_files = [f.stem for f in Path(".").glob("*.csv")]

print(csv_files)
