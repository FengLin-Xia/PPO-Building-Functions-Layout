"""
简单的New-API连接测试脚本

用于检查New-API配置是否正确，帮助诊断401错误等问题。
"""

import requests
import sys
import os
from typing import Optional


def test_new_api_connection(
    api_url: Optional[str] = None,
    api_key: Optional[str] = None,
    model: str = "gpt-3.5-turbo"
):
    """
    测试New-API连接
    
    Args:
        api_url: New-API地址，默认从环境变量或使用默认值
        api_key: API Key，默认从环境变量获取
        model: 模型名称，默认gpt-3.5-turbo
    """
    # 获取配置
    if api_url is None:
        api_url = os.getenv("NEW_API_BASE_URL", "http://localhost:3000/v1")
    
    if api_key is None:
        api_key = os.getenv("NEW_API_KEY")
    
    print("="*60)
    print("New-API 连接测试")
    print("="*60)
    print(f"API URL: {api_url}")
    print(f"Model: {model}")
    print(f"API Key: {'已设置' if api_key else '❌ 未设置'}")
    
    if not api_key:
        print("\n❌ 错误: API Key未设置!")
        print("\n请设置API Key的方法:")
        print("1. 环境变量: export NEW_API_KEY=sk-your-key-here")
        print("2. 命令行参数: python test_new_api_connection.py --llm-api-key sk-your-key-here")
        return False
    
    if not api_key.startswith("sk-"):
        print(f"\n⚠️  警告: API Key格式可能不正确（应该以'sk-'开头）")
        print(f"   当前Key开头: {api_key[:10]}...")
    
    # 构建请求URL
    if not api_url.endswith("/chat/completions"):
        if api_url.endswith("/v1"):
            url = f"{api_url}/chat/completions"
        elif api_url.endswith("/"):
            url = f"{api_url}chat/completions"
        else:
            url = f"{api_url}/v1/chat/completions"
    else:
        url = api_url
    
    print(f"\n请求URL: {url}")
    
    # 准备请求
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": model,
        "messages": [
            {"role": "user", "content": "测试消息：请回复'Hello'"}
        ],
        "max_tokens": 10,
        "temperature": 0.1
    }
    
    print("\n正在测试连接...")
    print("-"*60)
    
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        
        print(f"HTTP状态码: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ 连接成功!")
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                print(f"模型回复: {content}")
            print("\n🎉 New-API配置正确，可以正常使用!")
            return True
        
        elif response.status_code == 401:
            print("❌ 401错误: 认证失败（Unauthorized）")
            print("\n可能的原因:")
            print("1. API Key错误或不存在")
            print("2. API Key没有访问模型的权限")
            print("3. API Key格式不正确")
            print("\n解决方法:")
            print("1. 登录New-API管理界面: http://localhost:3000")
            print("2. 检查'API Keys'页面，确认Key是否存在")
            print("3. 确认Key有访问模型的权限")
            print("4. 如果Key不存在，创建一个新的Key")
            try:
                error_detail = response.json()
                print(f"\n错误详情: {error_detail}")
            except:
                print(f"\n响应内容: {response.text[:200]}")
            return False
        
        elif response.status_code == 503:
            print("❌ 503错误: 服务不可用（Service Unavailable）")
            print("\n可能的原因:")
            print("1. 没有配置模型渠道")
            print("2. 模型渠道无法连接")
            print("3. 模型渠道状态异常")
            print("\n解决方法:")
            print("1. 登录New-API管理界面: http://localhost:3000")
            print("2. 检查'渠道'或'模型管理'页面")
            print("3. 确认已添加模型渠道（如OpenAI）")
            print("4. 确认渠道状态正常")
            try:
                error_detail = response.json()
                print(f"\n错误详情: {error_detail}")
            except:
                print(f"\n响应内容: {response.text[:200]}")
            return False
        
        else:
            print(f"❌ 错误: HTTP {response.status_code}")
            try:
                error_detail = response.json()
                print(f"\n错误详情: {error_detail}")
            except:
                print(f"\n响应内容: {response.text[:200]}")
            return False
    
    except requests.exceptions.ConnectionError:
        print("❌ 连接错误: 无法连接到New-API服务")
        print(f"\n请检查:")
        print(f"1. New-API服务是否运行（访问 http://localhost:3000 测试）")
        print(f"2. URL是否正确: {api_url}")
        print(f"3. 网络连接是否正常")
        return False
    
    except requests.exceptions.Timeout:
        print("❌ 超时错误: 请求超时")
        print("\n请检查:")
        print("1. New-API服务是否正常运行")
        print("2. 网络连接是否正常")
        return False
    
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="测试New-API连接")
    parser.add_argument(
        "--llm-api-url",
        type=str,
        default=None,
        help="New-API URL (default: http://localhost:3000/v1 or from NEW_API_BASE_URL env)"
    )
    parser.add_argument(
        "--llm-api-key",
        type=str,
        default=None,
        help="New-API Key (default: from NEW_API_KEY env)"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-3.5-turbo",
        help="Model name to test (default: gpt-3.5-turbo)"
    )
    
    args = parser.parse_args()
    
    success = test_new_api_connection(
        api_url=args.llm_api_url,
        api_key=args.llm_api_key,
        model=args.model
    )
    
    if success:
        print("\n" + "="*60)
        print("✅ 测试通过！可以使用这个配置运行 inference_llm.py")
        print("="*60)
        sys.exit(0)
    else:
        print("\n" + "="*60)
        print("❌ 测试失败！请根据上面的提示检查配置")
        print("="*60)
        sys.exit(1)


if __name__ == "__main__":
    main()


