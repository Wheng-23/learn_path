import json
import re
import random
import uuid
from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain.chains.llm import LLMChain
from langchain_core.prompts import ChatPromptTemplate

from fastapi import FastAPI,Depends, HTTPException, status
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi.responses import RedirectResponse,FileResponse, JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from datetime import timedelta

import config
from tools.assessment_tool import assess_knowledge_levels
from prompts.system_prompts import CONCEPT_EXPLANATION_PROMPT, COMPREHENSIVE_PLAN_PROMPT, INTENT_CLASSIFICATION_PROMPT
from database import init_db, save_assessment_results, get_user_history, User, SessionLocal
from security import verify_password, get_password_hash, create_access_token, SECRET_KEY, ALGORITHM
import numpy as np
# --- 初始化应用和资源 ---
app = FastAPI()

@app.on_event("startup")
def on_startup():
    """在应用启动时，初始化数据库并创建一个模拟用户（如果不存在）"""
    init_db()
    db = SessionLocal()
    user = db.query(User).filter(User.username == "test_user").first()
    if not user:
        print("创建用于测试的模拟用户 'test_user' (密码: 123456)...")
        new_user = User(username="test_user", hashed_password=get_password_hash("123456"))
        db.add(new_user)
        db.commit()
    db.close()

# --- 全局加载资源 ---
#  加载评分标准
try:
    with open("data/knowledge_network.json", "r", encoding="utf-8") as f:
        KNOWLEDGE_NETWORK = json.load(f)
    print(f"富信息知识网络加载成功，共找到 {len(KNOWLEDGE_NETWORK)} 个知识点。")
    ASSESSMENT_RUBRIC_ALL = [
        {"knowledge_point": topic, **details}
        for topic, details in KNOWLEDGE_NETWORK.items()
        if "question" in details
    ]
    print(f"成功提取 {len(ASSESSMENT_RUBRIC_ALL)} 条可评估的评分标准。")
except Exception as e:
    print(f"错误：加载 data/knowledge_network.json 文件或处理时出错。{e}")
    exit()

# 这个字典将存储所有用户的会话状态
sessions: Dict[str, Dict[str, Any]] = {}
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# 3. 初始化 LLM
LLM = ChatOpenAI(
    model=config.MODEL_NAME,
    openai_api_key=config.OPENROUTER_API_KEY,
    openai_api_base=config.OPENROUTER_BASE_URL,
    temperature=0.1,
    # OpenRouter 推荐添加额外的 HTTP Headers，这是一个好习惯
    default_headers={
        "HTTP-Referer": "http://localhost:8000",  # 将 localhost 替换为你的项目URL
        "X-Title": "AI Tutor for Communication Principles",  # 你的项目名称
    }
)

# --- 3. 定义API的数据模型 ---
class ChatRequest(BaseModel):
    message: str

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    db.close()
    if user is None:
        raise credentials_exception
    return user

# --- 新增：Pydantic 模型用于注册 ---
class UserCreate(BaseModel):
    username: str
    password: str

# --- 新增：注册API端点 ---
@app.post("/register")
def register_user(user: UserCreate):
    db = SessionLocal()
    db_user = db.query(User).filter(User.username == user.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="用户名已存在")
    hashed_password = get_password_hash(user.password)
    new_user = User(username=user.username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    db.close()
    return {"username": new_user.username, "message": "注册成功"}

# --- 新增：登录获取Token的API端点 ---
@app.post("/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    db = SessionLocal()
    user = db.query(User).filter(User.username == form_data.username).first()
    db.close()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


# --- 4. 创建API端点 ---
@app.post("/chat")
async def handle_chat(request: ChatRequest,current_user: User = Depends(get_current_user)):
    user_input = request.message
    user_id = current_user.id

    # 使用 user_id 作为 session 的 key
    if user_id not in sessions:
        sessions[user_id] = {"state": "IDLE", "quiz_items": [], "answers": []}
    session = sessions[user_id]

    # --- 核心逻辑：根据状态处理用户输入 ---
    if session["state"] == "IDLE":
        # 意图识别
        intent_chain = LLMChain(llm=LLM, prompt=INTENT_CLASSIFICATION_PROMPT)
        intent_result = await intent_chain.ainvoke({"user_input": user_input})
        intent = intent_result['text'].strip().upper()
        print(f"用户 {user_id} ({current_user.username}) - 意图: {intent}")

        # 步骤 2: 根据不同意图执行不同逻辑
        if intent == 'LEARNING_PATH':
            # 行为A: 启动评估流程 (同之前)
            num_questions = min(3, len(ASSESSMENT_RUBRIC_ALL))
            selected_rubrics = random.sample(ASSESSMENT_RUBRIC_ALL, num_questions)
            session.update({"state": "IN_QUIZ", "quiz_items": selected_rubrics, "answers": []})
            reply = f"好的！为了给您量身定制学习路径，我需要先了解一下您的掌握情况。请先回答以下几个问题：\n\n问题 1: {selected_rubrics[0]['question']}"
            return {"reply": reply}

        elif intent == 'DOMAIN_QA':
            # 行为B: 直接回答技术问题
            qa_prompt = f"你是一位精通通信原理的AI专家。请清晰、准确地回答以下问题：\n\n问题: {user_input}"
            qa_response = await LLM.ainvoke(qa_prompt)
            return {"reply": qa_response.content}

        else:  # CHITCHAT or 其他未知情况
            general_prompt = f"你是一个友善、乐于助人的通用AI助手。请回答用户的问题。\n\n用户: {user_input}"
            general_response = await LLM.ainvoke(general_prompt)
            return {"reply": general_response.content}

    elif session["state"] == "IN_QUIZ":
        # 收集测验答案
        session["answers"].append(user_input)

        current_question_index = len(session["answers"])
        quiz_items = session["quiz_items"]
        if current_question_index < len(quiz_items):
            # 提出下一个问题
            next_question = quiz_items[current_question_index]['question']
            reply = f"问题 {current_question_index + 1}: {next_question}"
            return {"reply": reply}
        else:
            # 所有问题回答完毕，开始评估和规划
            print(f"用户 {user_id} ({current_user.username}): 测验完成，开始评估...")
            assessment_result_str = assess_knowledge_levels.invoke({
                "quiz_rubrics": quiz_items,
                "answers": session["answers"]
            })
            assessment_scores = {item['knowledge_point']: item for item in json.loads(assessment_result_str)}
            assessment_report_obj = json.loads(assessment_result_str)
            save_assessment_results(user_id=user_id, results=assessment_report_obj)
            # 2. 为测验涉及的每个知识点，准备详细的上下文
            assessed_topics_details = []
            explanation_chain = LLMChain(llm=LLM, prompt=CONCEPT_EXPLANATION_PROMPT)

            for i, rubric in enumerate(quiz_items):
                topic_name = rubric["knowledge_point"]
                print(f"正在为 '{topic_name}' 准备上下文...")

                # 获取该知识点的详细讲解
                explanation_response = await explanation_chain.ainvoke({"topic_name": topic_name})

                # 获取该知识点的前置知识，并为每个前置知识查找其自身的定义和问题
                prerequisites_with_details = []
                prereq_names = KNOWLEDGE_NETWORK.get(topic_name, {}).get("prerequisites", [])
                for prereq_name in prereq_names:
                    prereq_info = KNOWLEDGE_NETWORK.get(prereq_name, {})
                    prerequisites_with_details.append({
                        "name": prereq_name,
                        "question": prereq_info.get("question"),  # 可能没有问题
                        "ideal_answer": prereq_info.get("ideal_answer")  # 可能没有理想答案
                    })

                assessed_topics_details.append({
                    "topic_name": topic_name,
                    "question": rubric["question"],
                    "student_answer": session["answers"][i],
                    "ideal_answer": rubric["ideal_answer"],
                    "assessment": assessment_scores.get(topic_name),
                    "detailed_explanation": explanation_response['text'],
                    "prerequisites": prerequisites_with_details,
                    "related_concepts": KNOWLEDGE_NETWORK.get(topic_name, {}).get("related_concepts", [])
                })

            # 3. 构建最终的、完整的报告对象
            comprehensive_report = {
                "overall_summary": f"本次测验共包含 {len(quiz_items)} 个知识点。",
                "assessed_topics": assessed_topics_details
            }

            # 4. 调用最终的规划Prompt
            print("正在请求LLM生成最终的复盘与规划...")
            plan_generation_chain = LLMChain(llm=LLM, prompt=COMPREHENSIVE_PLAN_PROMPT)
            final_plan_response = await plan_generation_chain.ainvoke({
                "comprehensive_report_json": json.dumps(comprehensive_report, ensure_ascii=False, indent=2)
            })

            reply = final_plan_response['text']
            sessions.pop(user_id, None)  # 完成后清除会话
            return {"reply": reply}


        # 默认或错误状态处理
    sessions.pop(user_id, None)
    return {"reply": "抱歉，程序流程出现了一些问题，会话已重置。请重新开始。"}


@app.get("/profile_data")
async def get_profile_data(current_user: User = Depends(get_current_user)):
    """
    获取并处理当前用户的学习者画像数据。
    """
    user_id = current_user.id
    username = current_user.username

    # 1. 从数据库获取最新的学习历史记录
    # get_user_history 返回一个字典 { "知识点": {"last_score": score, ...} }
    history = get_user_history(user_id)

    if not history:
        return {
            "username": username,
            "message": "暂无学习记录，快开始一次学习评估吧！"
        }

    # 2. 将数据处理成方便前端使用的格式
    mastery_details = []
    scores = []
    for point, details in history.items():
        score = details.get("last_score", 0)
        mastery_details.append({"knowledge_point": point, "score": score})
        scores.append(score)

    # 3. 计算统计指标
    overall_score = round(np.mean(scores), 2) if scores else 0
    total_tested = len(scores)

    # 排序以找出强项和弱项
    sorted_mastery = sorted(mastery_details, key=lambda x: x["score"], reverse=True)
    strengths = sorted_mastery[:3]  # 分数最高的3个
    weaknesses = sorted_mastery[-3:]  # 分数最低的3个
    weaknesses.reverse()  # 方便前端展示

    # 4. 返回结构化的JSON数据
    return {
        "username": username,
        "overall_score": overall_score,
        "total_tested_points": total_tested,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "mastery_details": mastery_details  # 用于绘制图表的详细数据
    }

@app.get("/knowledge_graph_data")
async def get_knowledge_graph_data(current_user: User = Depends(get_current_user)):
    """
    提供给前端D3.js使用的数据接口，返回整个知识网络。
    此路由受保护，需要有效token才能访问。
    """
    return JSONResponse(content=KNOWLEDGE_NETWORK)


# --- 挂载静态文件与根路径重定向 ---
@app.get("/")
async def read_root():
    """访问根路径时，自动重定向到登录页面"""
    return RedirectResponse(url="/login.html")

# --- 5. 挂载静态文件目录 ---       uvicorn backend_app:app --reload
# 这会让FastAPI能够提供 index.html, style.css 等文件
app.mount("/", StaticFiles(directory="static", html=True), name="static")