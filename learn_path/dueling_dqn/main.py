# main.py (Updated for Average Score Plot)
import torch
import numpy as np
from collections import deque
import matplotlib.pyplot as plt

import config
from environment import LearningEnv
from agent import DuelingDQNAgent, Experience


def train():
    """主训练循环"""
    env = LearningEnv()
    state_size = config.N_CONCEPTS * 2
    action_size = config.N_CONCEPTS
    agent = DuelingDQNAgent(state_size=state_size, action_size=action_size)

    scores = []  # 记录每轮的总奖励
    scores_window = deque(maxlen=100)  # 用于计算最近100轮的平均奖励
    avg_scores = []  # <--- 新增：用于存储每一轮的平均奖励历史
    epsilon = config.EPSILON_START

    print("🚀 开始训练...")
    for i_episode in range(1, config.N_EPISODES + 1):
        state = env.reset()
        score = 0
        episode_transitions = []

        for t in range(config.EPISODE_LENGTH):
            action = agent.act(state, epsilon)
            next_state, reward, done, _ = env.step(action)
            episode_transitions.append(Experience(state, action, reward, next_state, done))
            state = next_state
            score += reward
            if done:
                break

        # --- 经验回放与学习 ---
        for exp in episode_transitions:
            agent.memory.add(exp.state, exp.action, exp.reward, exp.next_state, exp.done)

        her_experiences = agent.apply_her(episode_transitions, config.HER_EXPAND_RATE)
        for her_exp in her_experiences:
            agent.memory.add(her_exp.state, her_exp.action, her_exp.reward, her_exp.next_state, her_exp.done)

        if len(agent.memory) > config.BATCH_SIZE:
            experiences = agent.memory.sample()
            agent.learn(experiences, config.GAMMA)

        epsilon = max(config.EPSILON_END, epsilon - (config.EPSILON_START - config.EPSILON_END) / config.EPSILON_DECAY)

        # --- 记录和打印日志 ---
        scores_window.append(score)
        scores.append(score)
        current_avg_score = np.mean(scores_window)  # <--- 计算当前平均分
        avg_scores.append(current_avg_score)  # <--- 存入历史列表

        if i_episode % config.PRINT_EVERY == 0:
            print(f"Episode {i_episode}\t"
                  f"平均奖励: {current_avg_score:.4f}\t"
                  f"Epsilon: {epsilon:.4f}")

    print("✅ 训练完成!")
    torch.save(agent.policy_net.state_dict(), 'smart_tutor_model.pth')
    print("✅ 模型已保存到 smart_tutor_model.pth")
    # v-- 返回两个列表 --v
    return scores, avg_scores


def plot_scores(scores, avg_scores):
    """
    绘制奖励曲线，包含原始得分和平均得分
    """
    fig = plt.figure(figsize=(12, 6))  # 加大画布尺寸
    ax = fig.add_subplot(111)

    # 绘制原始得分（半透明灰色）
    ax.plot(np.arange(len(scores)), scores, color='gray', alpha=0.6, label='Per-Episode Score')

    # 绘制百轮平均得分（蓝色实线）
    ax.plot(np.arange(len(avg_scores)), avg_scores, color='blue', linewidth=2,
            label='100-Episode Average')

    plt.ylabel('Cumulative Reward')
    plt.xlabel('Episode #')
    plt.title('Trend of scores and average reward during training')
    plt.legend(loc='upper left')  # 添加图例
    plt.grid(True)
    plt.show()


if __name__ == "__main__":
    # v-- 接收两个返回值 --v
    scores, avg_scores = train()
    # v-- 传入两个列表 --v
    plot_scores(scores, avg_scores)