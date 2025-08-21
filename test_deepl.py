import os
import deepl

# --- 请确保此脚本和你的 deepl_api_key.txt 在同一个文件夹下 ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEEPL_API_KEY_FILE = os.path.join(SCRIPT_DIR, "deepl_api_key.txt")

print("开始测试DeepL API密钥...")

# 1. 检查API密钥文件是否存在
if not os.path.exists(DEEPL_API_KEY_FILE):
    print(f"错误：找不到API密钥文件 {DEEPL_API_KEY_FILE}")
    exit()

# 2. 读取API密钥
with open(DEEPL_API_KEY_FILE, 'r', encoding='utf-8') as f:
    api_key = f.read().strip()

if not api_key:
    print("错误：API密钥文件为空。")
    exit()

print("成功读取API密钥。正在尝试连接DeepL服务器...")

# 3. 使用密钥进行翻译测试
try:
    # 初始化翻译器
    translator = deepl.Translator(api_key)

    # 尝试翻译一个简单的词
    result = translator.translate_text("Hello", target_lang="DE")

    # 检查结果
    print(f"翻译成功！ \"Hello\" 的德语翻译是: \"{result.text}\"")
    print("结论：你的API密钥有效，并且网络连接正常！")

except deepl.exceptions.AuthorizationError:
    print("结论：认证失败！你的API密钥是无效的或不正确的。")
except Exception as e:
    print(f"出现未知错误: {e}")
    print("结论：测试失败。请检查你的网络连接或防火墙设置。")
