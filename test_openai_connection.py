"""测试OpenAI API连接"""
import os
import sys
from llm_actor_reflection import OpenAIClient

def main():
    print("="*60)
    print("OpenAI API 连接测试")
    print("="*60)
    
    # 1. 检查API Key
    print("\n[1] 检查API Key:")
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        # 只显示前10个字符和后4个字符，中间用*代替
        if len(api_key) > 14:
            masked_key = api_key[:10] + "*" * (len(api_key) - 14) + api_key[-4:]
        else:
            masked_key = "*" * len(api_key)
        print(f"  ✅ 找到API Key: {masked_key}")
        print(f"  ✅ 长度: {len(api_key)} 字符")
        if api_key.startswith("sk-"):
            print(f"  ✅ 格式正确 (以 'sk-' 开头)")
        else:
            print(f"  ⚠️  格式可能不正确 (应该以 'sk-' 开头)")
    else:
        print(f"  ❌ 未找到API Key")
        print(f"     请设置环境变量: OPENAI_API_KEY")
        print(f"     或在运行 inference_llm.py 时使用 --llm-api-key 参数")
        return
    
    # 2. 测试连接
    print("\n[2] 测试API连接:")
    try:
        client = OpenAIClient(api_key=api_key)
        print("  ✅ 客户端创建成功")
    except Exception as e:
        print(f"  ❌ 客户端创建失败: {e}")
        return
    
    # 3. 发送测试请求
    print("\n[3] 发送测试请求:")
    print("  模型: gpt-3.5-turbo")
    print("  提示: 'Hello'")
    print("  正在测试...")
    
    try:
        result = client.generate(
            prompt="Hello",
            model="gpt-3.5-turbo",
            max_tokens=5,
            temperature=0.1
        )
        print(f"  ✅ API调用成功!")
        print(f"  ✅ 响应: {result}")
        print("\n" + "="*60)
        print("✅ OpenAI API 连接正常，可以运行推理!")
        print("="*60)
    except RuntimeError as e:
        print(f"  ❌ API调用失败:")
        print(f"  {e}")
        print("\n" + "="*60)
        print("❌ OpenAI API 连接失败，请检查:")
        print("="*60)
        print("1. API Key是否正确")
        print("2. API Key是否有效（未过期）")
        print("3. 网络连接是否正常")
        print("4. 账户是否有足够的余额")
    except Exception as e:
        print(f"  ❌ 未知错误: {e}")

if __name__ == "__main__":
    main()

