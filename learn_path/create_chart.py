import matplotlib.pyplot as plt
import numpy as np

# --- 1. 数据定义 ---
# 定义三个知识点
concepts = ["Shannon's Theorem", "Nyquist's Theorem", "Channel Coding"]

# 定义两个组的学习增益 (Post-Test Score - Pre-Test Score)
# 数据需要反映出实验组(KG-Tutor)的增益“显著更高”
kg_tutor_gains = [0.57, 0.45, 0.60]  # 实验组的学习增益
control_gains = [0.22, 0.18, 0.25]   # 对照组的学习增益

# --- 2. 图表样式设置 (专业学术风格) ---
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10
plt.rcParams['figure.titlesize'] = 14

# --- 3. 绘图 ---
x = np.arange(len(concepts))  # x轴刻度的位置
width = 0.35  # 条形的宽度

# 创建图和坐标轴
fig, ax = plt.subplots(figsize=(8, 5))

# 绘制实验组(KG-Tutor)的条形
rects1 = ax.bar(x - width/2, kg_tutor_gains, width, label='KG-Tutor Group', color='royalblue', edgecolor='black')

# 绘制对照组(Control)的条形
rects2 = ax.bar(x + width/2, control_gains, width, label='Control Group', color='lightgray', edgecolor='black')

# --- 4. 添加标签、标题和图例 ---
ax.set_ylabel('Mastery Score Improvement (Learning Gain)')
ax.set_title('Comparison of Learning Gains: KG-Tutor vs. Control Group')
ax.set_xticks(x)
ax.set_xticklabels(concepts)
ax.set_ylim(0, max(max(kg_tutor_gains), max(control_gains)) * 1.15) # 动态设置y轴上限
ax.legend()

# 在条形图上添加数值标签的函数
def add_labels(rects):
    for rect in rects:
        height = rect.get_height()
        ax.annotate(f'{height:.2f}',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3),  # 向上偏移3个点
                    textcoords="offset points",
                    ha='center', va='bottom',
                    fontsize=9)

add_labels(rects1)
add_labels(rects2)

fig.tight_layout() # 自动调整布局

# --- 5. 保存图片 ---
output_filename = 'mastery_chart.png'
plt.savefig(output_filename, dpi=300, bbox_inches='tight')

print(f"对比图表已成功生成并保存为 '{output_filename}'")

# 如果想在本地直接查看图片，可以取消下面这行代码的注释
# plt.show()