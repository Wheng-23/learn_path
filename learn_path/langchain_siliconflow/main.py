import json
import re
import random
from typing import List, Dict
from langchain_openai import ChatOpenAI
from langchain.chains.llm import LLMChain
from langchain_core.prompts import ChatPromptTemplate

import config
from tools.assessment_tool import assess_knowledge_levels
from prompts.system_prompts import CONCEPT_EXPLANATION_PROMPT, LEARNING_PLAN_PROMPT

# --- 全局加载资源 ---
# 1. 加载评分标准
try:
    with open("data/assessment_rubric.json", "r", encoding="utf-8") as f:
        ASSESSMENT_RUBRIC_ALL = json.load(f)
    print(f"成功加载 {len(ASSESSMENT_RUBRIC_ALL)} 条评分标准。")
except Exception as e:
    print(f"错误：无法加载 data/assessment_rubric.json 文件。{e}")
    exit()

# 2. 加载并解析知识图谱
try:
    with open("prompts/knowledge_base.md", "r", encoding="utf-8") as f:
        knowledge_base_md = f.read()
except FileNotFoundError:
    print("错误：找不到 prompts/knowledge_base.md 文件。")
    exit()


def parse_knowledge_graph(markdown_text: str) -> dict:
    # ... (此函数代码与上一版完全相同，此处省略以保持简洁)
    graph = {}
    lines = [line.strip() for line in markdown_text.strip().split('\n') if line.strip()]
    i = 0
    while i < len(lines) - 1:
        topic_line, prereq_line = lines[i], lines[i + 1]
        if not topic_line.startswith("前置知识:") and prereq_line.startswith("前置知识:"):
            topic = topic_line
            prereqs_str = prereq_line.replace("前置知识:", "").strip()
            prereqs = [p.strip() for p in prereqs_str.split('、')] if prereqs_str.lower() not in ["无", "none",
                                                                                                 ""] else []
            graph[topic] = prereqs
            i += 2
        else:
            i += 1
    print(f"知识图谱解析完成，共找到 {len(graph)} 个知识点。")
    return graph


KNOWLEDGE_GRAPH = parse_knowledge_graph(knowledge_base_md)

# 3. 初始化 LLM
LLM = ChatOpenAI(
    model=config.MODEL_NAME,
    openai_api_key=config.SILICONFLOW_API_KEY,
    openai_api_base=config.SILICONFLOW_BASE_URL,
    temperature=0.1
)

# user_answers = [
#
# "香农定理是一个公式，定义了信道容量的理论值。", # 故意回答得比较简单
#
# "调制就是把低频信号弄到高频载波上，方便在空中发出去。有调幅和调频。",
#
# "信噪比是信号和噪声的对比，这个比值越大，信号越清楚。",
#
# "就是说，在对一个码元进行判决的时候，其他码元对它的影响正好是零，这样它们就不会串扰了。"
#
# ]
# --- 主要工作流函数 ---

def run_assessment_and_planning():
    """执行评估和规划的核心流程"""
    # --- 流程1: 动态随机出题并获取用户回答 ---
    print("\nAI导师: 好的！为了给您量身定制学习路径，请先回答以下几个问题：")

    num_questions = min(3, len(ASSESSMENT_RUBRIC_ALL))  # 最多选3道题
    selected_rubrics = random.sample(ASSESSMENT_RUBRIC_ALL, num_questions)

    user_answers = []
    for i, rubric in enumerate(selected_rubrics):
        print(f"\n问题 {i + 1}: {rubric['question']}")
        answer = input("您的回答: ")
        user_answers.append(answer)

    # --- 流程2: 调用评估工具 ---
    # 注意：工具现在需要评分标准作为参数
    # 因为工具的参数必须是可序列化的，我们将rubrics列表转换为JSON字符串
    assessment_result_str = assess_knowledge_levels.invoke({
        "quiz_rubrics": selected_rubrics,
        "answers": user_answers
    })

    # --- 流程3 & 4: 分析、讲解并生成最终计划 (与上一版类似) ---
    def get_weakest_point(report_str):
        try:
            report_list = json.loads(report_str)
            if not report_list: return "通信原理"
            weakest = min(report_list, key=lambda x: x.get('final_score', 1.0))
            return weakest.get('knowledge_point', "通信原理")
        except:
            return "通信原理"

    weakest_point = get_weakest_point(assessment_result_str)
    prerequisites = KNOWLEDGE_GRAPH.get(weakest_point, [])

    print(f"\n--- AI正在分析您的薄弱点: {weakest_point} ---")
    print(f"--- AI正在生成 '{weakest_point}' 的详细讲解 ---")
    explanation_chain = LLMChain(llm=LLM, prompt=CONCEPT_EXPLANATION_PROMPT)
    explanation_response = explanation_chain.invoke({"topic_name": weakest_point})
    detailed_explanation = explanation_response['text']

    print("--- AI正在综合所有信息，为您生成最终学习计划 ---")
    plan_generation_chain = LLMChain(llm=LLM, prompt=LEARNING_PLAN_PROMPT)
    final_plan_response = plan_generation_chain.invoke({
        "assessment_report": assessment_result_str,
        "weakest_point": weakest_point,
        "prerequisites": ", ".join(prerequisites) if prerequisites else "无",
        "detailed_explanation": detailed_explanation
    })

    print("\n================ AI导师最终建议 ================")
    print(final_plan_response['text'])
    print("============================================")


def main():
    """程序主入口，负责意图识别和流程调度"""
    print("\n你好！我是您的通信原理AI导师。您可以随时向我请求学习路径。")
    print("例如，输入：'帮我生成一个学习路径' 或 '我想开始学习'")

    intent_detection_prompt = ChatPromptTemplate.from_template(
        "分析以下用户输入。如果用户表达了想要开始学习或生成学习路径的意图，请只回答 'START'。否则，请只回答 'PASS'。\n\n用户输入: {user_input}"
    )
    intent_chain = LLMChain(llm=LLM, prompt=intent_detection_prompt)

    while True:
        user_input = input("\n您: ")
        if user_input.lower() in ['exit', 'quit', '退出']:
            print("再见！")
            break

        # --- 意图识别 ---
        intent_result = intent_chain.invoke({"user_input": user_input})
        intent = intent_result['text'].strip().upper()

        if intent == 'START':
            run_assessment_and_planning()
            print("\n本次学习计划已生成。如果您想开始新一轮的评估，可以再次请求。")
        else:
            print("AI导师: 我暂时只能为您生成学习路径。如果您准备好了，请告诉我。")


if __name__ == "__main__":
    main()