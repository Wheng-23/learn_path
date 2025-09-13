# config.py
# 存放所有超参数和配置

# 环境配置
N_CONCEPTS = 10  # 知识概念的数量
N_PRACTICES_PER_CONCEPT = 5 # 每个概念下的练习数量
MAX_MASTERY = 1.0 # 最大掌握度
MASTERY_THRESHOLD = 0.8 # 掌握度阈值（用于HER）
EPISODE_LENGTH = 15 # 每个学习序列（episode）的最大步数
BETA = 0.1 # 练习选择器中的难度偏移参数

# 智能体（Agent）配置
GAMMA = 0.95  # 奖励折扣因子
LR = 1e-4  # 学习率
BATCH_SIZE = 64  # 训练批次大小
BUFFER_SIZE = 10000  # 经验回放池大小
TARGET_UPDATE_FREQ = 10  # 目标网络更新频率 (episodes)
EPSILON_START = 1.0 # epsilon-greedy策略的初始探索率
EPSILON_END = 0.05 # 最终探索率
EPSILON_DECAY = 1000 # 探索率衰减步数
TAU = 0.005 # 目标网络软更新系数

# HER (Hindsight Experience Replay) 配置
HER_EXPAND_RATE = 4 # 对于一个原始经验，额外生成HER经验的数量

# 训练配置
N_EPISODES = 500 # 总训练轮次
PRINT_EVERY = 10 # 每隔多少轮次打印一次训练信息