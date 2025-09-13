import json
from pathlib import Path
from typing import List, Dict, Any

from langchain_core.tools import tool
# 注意这里的 import 变化，我们引入了 models
from sentence_transformers import SentenceTransformer, util, models

# --- 最终解决方案：手动构建模型的两个核心组件 ---

# 1. 再次准备模型的绝对路径，这依然是好习惯
current_dir = Path(__file__).parent
MODEL_PATH = str((current_dir.parent / 'models' / 'text2vec-base-chinese').resolve())

print(f"正在从绝对路径 '{MODEL_PATH}' 手动组装语义评估模型...")

try:
    # 2. 手动创建第一个组件：Transformer 层
    # 这一步直接从你的本地文件夹加载预训练的 BERT/RoBERTa 等模型
    word_embedding_model = models.Transformer(MODEL_PATH)

    # 3. 手动创建第二个组件：Pooling 层
    # 这一步将 Transformer 输出的词向量进行“池化”（通常是取平均值）来获得一个句向量
    # 我们需要从上一步的模型中获取词向量的维度
    pooling_model = models.Pooling(word_embedding_model.get_word_embedding_dimension())

    # 4. 将这两个组件（零件）按顺序放入一个列表中，然后创建最终的 SentenceTransformer 模型
    semantic_model = SentenceTransformer(modules=[word_embedding_model, pooling_model])

    print("语义评估模型通过手动组装加载成功！")

except Exception as e:
    print(f"\n错误：手动组装模型时出错。")
    print("请最后一次确认 'models/text2vec-base-chinese' 文件夹中的模型文件是否完整。")
    print(f"详细错误: {e}")
    exit()


@tool
def assess_knowledge_levels(quiz_rubrics: List[Dict[str, Any]], answers: List[str]) -> str:
    """
    根据动态传入的评分标准(rubrics)和学生的回答列表，评估学生的知识点掌握水平。
    """
    print("\n--- 正在调用【动态版】评估工具 ---")

    if len(answers) != len(quiz_rubrics):
        return json.dumps({"error": f"答案数量({len(answers)})与问题数量({len(quiz_rubrics)})不匹配。"})

    final_assessments = []
    student_answer_embeddings = semantic_model.encode(answers, convert_to_tensor=True)
    ideal_answer_list = [item['ideal_answer'] for item in quiz_rubrics]
    ideal_answer_embeddings = semantic_model.encode(ideal_answer_list, convert_to_tensor=True)

    for i, rubric_item in enumerate(quiz_rubrics):
        student_answer = answers[i].lower()
        knowledge_point = rubric_item["knowledge_point"]

        # ... (内部的双重筛选评分逻辑保持不变) ...
        matched_keywords = [kw for kw in rubric_item["keywords"] if kw.lower() in student_answer]
        missed_keywords = [kw for kw in rubric_item["keywords"] if kw.lower() not in student_answer]
        keyword_score = len(matched_keywords) / len(rubric_item["keywords"]) if rubric_item["keywords"] else 0
        semantic_score = util.cos_sim(student_answer_embeddings[i], ideal_answer_embeddings[i]).item()
        final_score = 0.3 * keyword_score + 0.7 * semantic_score
        result = {
            "knowledge_point": knowledge_point,
            "final_score": round(final_score, 3),
            "details": {"keyword_score": round(keyword_score, 3), "semantic_score": round(semantic_score, 3),
                        "matched_keywords": matched_keywords, "missed_keywords": missed_keywords}
        }
        final_assessments.append(result)

    print(f"详细评估报告: {json.dumps(final_assessments, indent=2, ensure_ascii=False)}")
    print("--- 评估工具调用结束 ---\n")

    return json.dumps(final_assessments)