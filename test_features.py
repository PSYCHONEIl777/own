import httpx
import asyncio
import json

BASE_URL = "http://127.0.0.1:8000"

async def test_all():
    async with httpx.AsyncClient() as client:
        # 1. 登录
        print("--- 正在登录 ---")
        login_data = {
            "username": "neil",
            "password": "neil"
        }
        response = await client.post(f"{BASE_URL}/api/auth/login", data=login_data)
        if response.status_code != 200:
            print(f"登录失败: {response.text}")
            return
        
        login_result = response.json()
        session_id = login_result["session_id"]
        print(f"登录成功，Session ID: {session_id}")
        
        # 将 session_id 设置到 cookie 中
        client.cookies.set("session_id", session_id)

        # 2. 测试 AI 提供商
        print("\n--- 正在测试 AI 提供商 ---")
        response = await client.post(f"{BASE_URL}/api/ai/providers/openai/test")
        if response.status_code == 200:
            print(f"AI 提供商测试成功: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        else:
            print(f"AI 提供商测试失败: {response.text}")
            # 如果测试失败，可能无法进行后续步骤
            return

        # 3. 生成大纲
        print("\n--- 正在尝试生成大纲 ---")
        outline_request = {
            "topic": "人工智能在 2026 年的发展趋势",
            "scenario": "technology",
            "language": "zh",
            "network_mode": False
        }
        response = await client.post(f"{BASE_URL}/api/outline/generate", json=outline_request, timeout=60)
        if response.status_code == 200:
            outline_result = response.json()
            print("大纲生成成功！")
            print(f"标题: {outline_result['outline']['title']}")
            print(f"幻灯片数量: {len(outline_result['outline']['slides'])}")
            for i, slide in enumerate(outline_result['outline']['slides'][:3]):
                print(f"  幻灯片 {i+1}: {slide.get('title', '无标题')}")
        else:
            print(f"大纲生成失败: {response.text}")

        # 4. 获取方案/场景
        print("\n--- 正在获取可用方案 ---")
        response = await client.get(f"{BASE_URL}/api/scenarios")
        if response.status_code == 200:
            scenarios = response.json()
            print(f"获取到 {len(scenarios)} 个方案")
        else:
            print(f"获取方案失败: {response.text}")

if __name__ == "__main__":
    asyncio.run(test_all())
