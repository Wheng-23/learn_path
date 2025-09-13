import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

# Step 1: 生成模拟学生数据
np.random.seed(42)  # 确保可复现
num_students = 37

# 平均正确率（0.5 ~ 0.9）
avg_accuracy = np.random.uniform(0.5, 0.9, num_students)

# 平均答题时间间隔（10 ~ 30 分钟）
avg_interval = np.random.uniform(10, 30, num_students)

# 创建 DataFrame
df_students = pd.DataFrame({
    'user_id': [f'USER_{i+1}' for i in range(num_students)],
    'avg_accuracy': avg_accuracy,
    'avg_interval': avg_interval
})

print("原始学生数据前5条：")
print(df_students.head())

# Step 2: 特征标准化（可选）
scaler = StandardScaler()
features_scaled = scaler.fit_transform(df_students[['avg_accuracy', 'avg_interval']])

# Step 3: KMeans 聚类
kmeans = KMeans(n_clusters=3, random_state=42)
df_students['cluster'] = kmeans.fit_predict(features_scaled)

# Step 4: 可视化聚类结果
plt.figure(figsize=(8, 6))

# 用颜色区分三个类别
for cluster_id in range(3):
    cluster_data = df_students[df_students['cluster'] == cluster_id]
    plt.scatter(cluster_data['avg_accuracy'],
                cluster_data['avg_interval'],
                label=f'Cluster {cluster_id}',
                alpha=0.7)

# 标注中心点
centers = scaler.inverse_transform(kmeans.cluster_centers_)
plt.scatter(centers[:, 0], centers[:, 1], s=200, c='black', marker='X', label='Centroids')

# 图表设置
plt.title('Student Clustering Based on Accuracy and Answering Interval')
plt.xlabel('Average Accuracy')
plt.ylabel('Average Answering Interval (minutes)')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()