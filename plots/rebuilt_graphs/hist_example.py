import seaborn as sns
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

# Создаём синтетические данные с несколькими модами
np.random.seed(42)
mode1 = np.random.normal(loc=50, scale=10, size=300)
mode2 = np.random.normal(loc=100, scale=15, size=250)
mode3 = np.random.normal(loc=150, scale=12, size=200)

# Объединяем в один массив
data = np.concatenate([mode1, mode2, mode3])

# Создаём DataFrame
df = pd.DataFrame({"values": data})

# Рисуем гистограмму с KDE
sns.histplot(data=df, x="values", bins=40, kde=True, color="steelblue", edgecolor="black")
plt.title("Многомодовая гистограмма")
plt.xlabel("Значения")
plt.ylabel("Частота")

plt.savefig("hist_example", dpi=300)
