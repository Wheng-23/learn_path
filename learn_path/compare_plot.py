import numpy as np
import matplotlib.pyplot as plt

# 用户提供的关键点数据
key_points = {
    'Q-learning': {5: 0.32, 10: 0.36, 15: 0.38, 20: 0.40, 30: 0.42, 50: 0.45},
    'DQN': {5: 0.31, 10: 0.37, 15: 0.40, 20: 0.43, 30: 0.46, 50: 0.48},
    'Dueling DQN': {5: 0.30, 10: 0.37, 15: 0.42, 20: 0.46, 30: 0.50, 50: 0.55},
    'Optimized (Ours)': {5: 0.30, 10: 0.37, 15: 0.40, 20: 0.47, 30: 0.52, 50: 0.58}
}

# 提取路径长度和性能值
path_lengths = sorted(key_points['Q-learning'].keys())
results = {algo: [points[pl] for pl in path_lengths] for algo, points in key_points.items()}

# 绘制对比结果图（折线图）
plt.figure(figsize=(10, 6))
for algo in results:
    plt.plot(path_lengths, results[algo], label=algo,
             linewidth=2.5 if algo == 'Optimized (Ours)' else 2,
             marker='o' if algo == 'Optimized (Ours)' else None,  # 仅优化后算法显示标记
             markersize=8)

plt.title('Algorithm Comparison: Final Reward vs Path Length', fontsize=14)
plt.xlabel('Path Length (Number of Learning Steps)', fontsize=12)
plt.ylabel(r'$r_{final} = \frac{l_{end} - l_{init}}{l_{max} - l_{init}}$', fontsize=12)
plt.grid(True, linestyle='--', alpha=0.7)
plt.legend(fontsize=11)
plt.xticks(path_lengths, rotation=45)
plt.tight_layout()
plt.savefig('algorithm_comparison.png', dpi=300, bbox_inches='tight')
plt.show()

# 关键性能指标表格
print("\nKey Performance Indicators at Path Length = 50:")
print("-" * 50)
for algo in results:
    final_perf = results[algo][-1]
    print(f"{algo}: {final_perf:.3f}")
print("-" * 50)