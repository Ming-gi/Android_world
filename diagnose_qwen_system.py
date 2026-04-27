#!/usr/bin/env python3
"""快速诊断脚本 - 测试多智能体系统是否正常工作"""

import os
import sys

# 检查环境变量
print("=" * 70)
print("🔍 环境变量检查")
print("=" * 70)

qwen_key = os.environ.get('QWEN_API_KEY')
if qwen_key:
    print(f"✓ QWEN_API_KEY 已设置: {qwen_key[:10]}...{qwen_key[-4:]}")
else:
    print("✗ QWEN_API_KEY 未设置！")
    print("  请设置: set QWEN_API_KEY=your-key")
    sys.exit(1)

# 测试导入
print("\n" + "=" * 70)
print("🔍 导入模块检查")
print("=" * 70)

try:
    from android_world.agents import infer
    print("✓ infer 模块导入成功")
except ImportError as e:
    print(f"✗ infer 模块导入失败: {e}")
    sys.exit(1)

try:
    from android_world.agents import allocation_agent
    print("✓ allocation_agent 模块导入成功")
except ImportError as e:
    print(f"✗ allocation_agent 模块导入失败: {e}")
    sys.exit(1)

try:
    from android_world.agents import multi_agent_coordinator
    print("✓ multi_agent_coordinator 模块导入成功")
except ImportError as e:
    print(f"✗ multi_agent_coordinator 模块导入失败: {e}")
    sys.exit(1)

# 测试 Qwen LLM 包装器
print("\n" + "=" * 70)
print("🔍 Qwen LLM 包装器测试")
print("=" * 70)

try:
    qwen_turbo = infer.QwenWrapper(
        model_name='qwen-turbo',
        temperature=0.1,
        api_key=qwen_key
    )
    print("✓ QwenWrapper(qwen-turbo) 创建成功")
except Exception as e:
    print(f"✗ QwenWrapper 创建失败: {e}")
    sys.exit(1)

# 测试简单的LLM调用
print("\n" + "=" * 70)
print("🔍 测试LLM推理能力")
print("=" * 70)

try:
    print("  调用 LLM 中... 这可能需要几秒钟")
    response, _, _ = qwen_turbo.predict("你好，请回复'Hello'")
    print(f"✓ LLM 推理成功")
    print(f"  响应: {response[:100]}...")
except Exception as e:
    print(f"✗ LLM 推理失败: {e}")
    sys.exit(1)

# 测试 Allocation Agent
print("\n" + "=" * 70)
print("🔍 Allocation Agent 测试")
print("=" * 70)

try:
    alloc_agent = allocation_agent.AllocationAgent(
        llm=qwen_turbo,
        name='TestAllocationAgent'
    )
    print("✓ AllocationAgent 创建成功")
    
    print("  执行分配决策中... 这可能需要几秒钟")
    decision = alloc_agent.allocate("打开Chrome浏览器")
    print(f"✓ Allocation 执行成功")
    print(f"  - 使用M3A: {decision.use_m3a}")
    print(f"  - 置信度: {decision.confidence:.1%}")
    print(f"  - 分类: {decision.task_classification}")
    print(f"  - 推理: {decision.reasoning[:80]}...")
    
except Exception as e:
    print(f"✗ Allocation Agent 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("✅ 所有诊断测试通过！系统正常工作")
print("=" * 70)
print("\n现在可以运行:")
print("  python run.py --agent_name=multi_agent_auto --tasks=BrowserMaze --output_path=E:\\output")
