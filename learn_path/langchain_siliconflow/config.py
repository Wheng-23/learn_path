# config.py
import os
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()

# # 从环境变量中获取 SiliconFlow API Key
# SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY")
# # SiliconFlow 的 OpenAI 兼容 API 地址
# SILICONFLOW_BASE_URL = "https://api.siliconflow.cn/v1"
# 1. 从环境变量中获取 OpenRouter API Key
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# 2. OpenRouter 的 OpenAI 兼容 API 地址
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# 在 SiliconFlow 平台上选择一个合适的模型
# Qwen2-7B-Instruct 是一个性能很好的选择
MODEL_NAME = "deepseek/deepseek-r1-0528:free"

# 检查 API Key 是否已设置
if not OPENROUTER_API_KEY:
    raise ValueError("请在 .env 文件中设置您的 OPENROUTER_API_KEY")
#读取数据库配置
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME", "learn_path")

if not DB_PASSWORD:
    raise ValueError("请在 .env 文件中设置您的数据库密码 DB_PASSWORD")
# 构建 MySQL 连接字符串
DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"