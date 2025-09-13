import numpy as np
import matplotlib.pyplot as plt

# --- 请在这里填入您的实际实验数据 ---
# 示例数据：为每个模型在路径长度为5和20时设置性能值
results = {
    'TD-KTRL': [0.302, 0.471],   # 路径长度为5时性能0.35，为20时性能0.55
    'NDA-KTRL': [0.285, 0.449],  # 去除数据增强的模型
    'NKG-KTRL': [0.101, 0.123]   # 不使用知识图谱的模型
}
# ------------------------------------

# 定义模型的名称和路径长度
models = list(results.keys())
path_lengths = [5, 20]

# 设置绘图的参数
x = np.arange(len(path_lengths))  # x轴刻度的位置
width = 0.25  # 柱状图的宽度
multiplier = 0

# 创建图形和坐标轴
fig, ax = plt.subplots(figsize=(10, 6), layout='constrained')

# 循环遍历每个模型并绘制其柱状图
for model, measurement in results.items():
    offset = width * multiplier
    rects = ax.bar(x + offset, measurement, width, label=model)
    multiplier += 1

# 添加标题、标签和图例
ax.set_title('Ablation Study: Model Performance vs. Path Length', fontsize=14)
ax.set_xlabel('Path Length (Number of Learning Steps)', fontsize=12)
ax.set_ylabel(r'$r_{final} = \frac{l_{end} - l_{init}}{l_{max} - l_{init}}$', fontsize=14)
ax.set_xticks(x + width, path_lengths)
ax.legend(loc='upper left', ncols=len(models), fontsize=11)
ax.grid(True, linestyle='--', alpha=0.6, axis='y')
ax.set_ylim(0, max(max(v) for v in results.values()) * 1.2) # 动态调整y轴上限

# 保存图像
plt.savefig('ablation_study_comparison.png', dpi=300, bbox_inches='tight')

# 打印关键性能指标表格
print("Key Performance Indicators:")
print("-" * 55)
print(f"{'Model':<12} | {'Path Length = 5':<20} | {'Path Length = 20':<20}")
print("-" * 55)
for model, perfs in results.items():
    perf_5, perf_20 = perfs
    print(f"{model:<12} | {perf_5:<20.3f} | {perf_20:<20.3f}")
print("-" * 55)

plt.show() # 如果您在本地运行并希望直接看到图像，可以取消此行的注释