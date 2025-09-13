# environment.py
import numpy as np
import config


class LearningEnv:
    """
    模拟学生学习的强化学习环境
    - State: 学生对所有知识概念的掌握度向量
    - Action: 选择要学习的知识概念
    - Reward: 根据学习后掌握度的提升来计算
    """

    def __init__(self):
        self.n_concepts = config.N_CONCEPTS
        self.n_practices = config.N_PRACTICES_PER_CONCEPT
        self.max_mastery = config.MAX_MASTERY

        # 为每个概念的练习随机生成一个固定的难度
        self.practice_difficulties = {
            c: np.linspace(0.1, 0.9, self.n_practices) for c in range(self.n_concepts)
        }

    def reset(self):
        """重置环境，开始一个新的学习序列"""
        # 初始掌握度为0
        self.mastery_levels = np.zeros(self.n_concepts, dtype=np.float32)
        # 随机选择一个最终学习目标
        self.target_concept = np.random.randint(0, self.n_concepts)
        self.steps = 0
        return self._get_state()

    def _get_state(self):
        """将学生掌握度和目标概念拼接成状态向量"""
        target_one_hot = np.zeros(self.n_concepts, dtype=np.float32)
        target_one_hot[self.target_concept] = 1.0
        # 状态 = [当前所有概念的掌握度, 目标概念的one-hot编码]
        return np.concatenate([self.mastery_levels, target_one_hot])

    def _select_practice(self, concept_id):
        """
        固定的练习选择器策略 (论文公式2)
        选择难度与 (当前掌握度 + beta) 最接近的练习
        """
        current_mastery = self.mastery_levels[concept_id]
        target_difficulty = current_mastery + config.BETA

        difficulties = self.practice_difficulties[concept_id]

        # 找到最接近的练习难度
        closest_practice_idx = np.argmin(np.abs(difficulties - target_difficulty))
        chosen_difficulty = difficulties[closest_practice_idx]

        return chosen_difficulty

    def step(self, action_concept_id):
        """
        执行一个动作（选择一个概念学习）
        """
        self.steps += 1

        l_before = self.mastery_levels[action_concept_id]

        # 1. 选择练习 (固定策略)
        practice_difficulty = self._select_practice(action_concept_id)

        # 2. 模拟学习过程，更新掌握度
        # 简化模型：学习效果与 (练习难度 - 当前掌握度) 的差值有关
        # 难度适中时，提升最大
        mastery_gain = np.exp(-10 * (practice_difficulty - l_before) ** 2) * 0.2

        l_after = min(l_before + mastery_gain, self.max_mastery)
        self.mastery_levels[action_concept_id] = l_after

        # 3. 计算奖励 (论文中的 re_t)
        # 奖励只与"最终目标概念"的掌握度提升有关
        reward = 0
        if action_concept_id == self.target_concept:
            # 防止分母为0
            if self.max_mastery - l_before > 1e-6:
                reward = (l_after - l_before) / (self.max_mastery - l_before)
            else:
                reward = 0

        # 4. 获取新状态并判断是否结束
        next_state = self._get_state()
        done = self.steps >= config.EPISODE_LENGTH

        return next_state, reward, done, {"target": self.target_concept}