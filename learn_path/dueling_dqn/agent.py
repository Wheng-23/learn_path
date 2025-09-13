# agent.py
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
import numpy as np
import random
from collections import namedtuple, deque
import config

# 定义经验回放的数据结构
Experience = namedtuple("Experience", field_names=["state", "action", "reward", "next_state", "done"])


class DuelingDQN(nn.Module):
    """Dueling DQN 网络模型"""

    def __init__(self, state_size, action_size):
        super(DuelingDQN, self).__init__()

        # 状态输入 = 概念掌握度(N) + 目标(N)
        self.state_size = state_size
        self.action_size = action_size

        # 共享层
        self.feature_layer = nn.Sequential(
            nn.Linear(self.state_size, 128),
            nn.ReLU(),
        )

        # 状态价值流 (Value Stream)
        self.value_stream = nn.Sequential(
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, 1)  # 输出一个V(s)值
        )

        # 优势流 (Advantage Stream)
        self.advantage_stream = nn.Sequential(
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, self.action_size)  # 输出每个动作的A(s,a)
        )

    def forward(self, state):
        features = self.feature_layer(state)
        values = self.value_stream(features)
        advantages = self.advantage_stream(features)

        # 组合 V(s) 和 A(s,a) -> Q(s,a)
        # Q(s,a) = V(s) + (A(s,a) - mean(A(s,a)))
        q_values = values + (advantages - advantages.mean(dim=1, keepdim=True))
        return q_values


class ReplayBuffer:
    """固定大小的经验回放池"""

    def __init__(self, buffer_size, batch_size):
        self.memory = deque(maxlen=buffer_size)
        self.batch_size = batch_size

    def add(self, state, action, reward, next_state, done):
        """向池中添加一条新经验"""
        e = Experience(state, action, reward, next_state, done)
        self.memory.append(e)

    def sample(self):
        """从池中随机采样一批经验"""
        experiences = random.sample(self.memory, k=self.batch_size)

        # 将一批经验转换为torch张量
        states = torch.from_numpy(np.vstack([e.state for e in experiences if e is not None])).float()
        actions = torch.from_numpy(np.vstack([e.action for e in experiences if e is not None])).long()
        rewards = torch.from_numpy(np.vstack([e.reward for e in experiences if e is not None])).float()
        next_states = torch.from_numpy(np.vstack([e.next_state for e in experiences if e is not None])).float()
        dones = torch.from_numpy(np.vstack([e.done for e in experiences if e is not None]).astype(np.uint8)).float()

        return (states, actions, rewards, next_states, dones)

    def __len__(self):
        return len(self.memory)


class DuelingDQNAgent:
    """Dueling DQN 智能体"""

    def __init__(self, state_size, action_size):
        self.state_size = state_size
        self.action_size = action_size

        # 初始化策略网络和目标网络
        self.policy_net = DuelingDQN(state_size, action_size)
        self.target_net = DuelingDQN(state_size, action_size)
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()  # 目标网络不进行训练

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=config.LR)
        self.memory = ReplayBuffer(config.BUFFER_SIZE, config.BATCH_SIZE)

        self.t_step = 0  # 用于epsilon衰减的计数器

    def act(self, state, epsilon=0.):
        """根据当前状态和epsilon-greedy策略选择一个动作"""
        state = torch.from_numpy(state).float().unsqueeze(0)

        self.policy_net.eval()
        with torch.no_grad():
            action_values = self.policy_net(state)
        self.policy_net.train()

        # Epsilon-greedy
        if random.random() > epsilon:
            return np.argmax(action_values.cpu().data.numpy())
        else:
            return random.choice(np.arange(self.action_size))

    def learn(self, experiences, gamma):
        """从一批经验中学习"""
        states, actions, rewards, next_states, dones = experiences

        # 1. 从目标网络计算目标Q值: Q_target = r + gamma * max_a' Q_target(s', a')
        Q_targets_next = self.target_net(next_states).detach().max(1)[0].unsqueeze(1)
        Q_targets = rewards + (gamma * Q_targets_next * (1 - dones))

        # 2. 从策略网络计算预测的Q值
        Q_expected = self.policy_net(states).gather(1, actions)

        # 3. 计算损失 (MSE)
        loss = F.mse_loss(Q_expected, Q_targets)

        # 4. 优化模型
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        # 5. 软更新目标网络
        self.soft_update(self.policy_net, self.target_net, config.TAU)

    def soft_update(self, local_model, target_model, tau):
        """软更新模型参数: target_w = tau*local_w + (1-tau)*target_w"""
        for target_param, local_param in zip(target_model.parameters(), local_model.parameters()):
            target_param.data.copy_(tau * local_param.data + (1.0 - tau) * target_param.data)

    def apply_her(self, episode_transitions, expand_rate):
        """
        应用事后经验回放 (Hindsight Experience Replay)
        论文中的 Algorithm 2
        """
        her_transitions = []
        for t in range(len(episode_transitions)):
            # 检查是否满足HER条件：某个概念的掌握度达到了阈值
            state_t, action_t, _, next_state_t, _ = episode_transitions[t]
            mastery_levels_next = next_state_t[:config.N_CONCEPTS]

            # 检查被操作的那个概念是否达到了掌握阈值
            if mastery_levels_next[action_t] > config.MASTERY_THRESHOLD:

                # 将这个成功掌握的概念作为新的"事后"目标
                hindsight_goal = action_t

                # 为此前的所有步骤生成新的经验
                for step_idx in range(t + 1):
                    s, a, _, ns, d = episode_transitions[step_idx]

                    # 重新构建状态和下一状态 (用新的目标替换旧目标)
                    s_mastery = s[:config.N_CONCEPTS]
                    ns_mastery = ns[:config.N_CONCEPTS]

                    new_goal_one_hot = np.zeros(config.N_CONCEPTS)
                    new_goal_one_hot[hindsight_goal] = 1.0

                    new_s = np.concatenate([s_mastery, new_goal_one_hot])
                    new_ns = np.concatenate([ns_mastery, new_goal_one_hot])

                    # 重新计算奖励
                    # 如果当前步骤操作的概念就是我们的"事后目标"，那么就有奖励
                    new_reward = 0
                    if a == hindsight_goal:
                        l_before = s_mastery[a]
                        l_after = ns_mastery[a]
                        if config.MAX_MASTERY - l_before > 1e-6:
                            new_reward = (l_after - l_before) / (config.MAX_MASTERY - l_before)

                    # 添加新的"事后"经验
                    her_transitions.append(Experience(new_s, a, new_reward, new_ns, d))

        return her_transitions