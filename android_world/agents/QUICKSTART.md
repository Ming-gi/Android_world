# 快速开始指南 - 多Agent任务分配系统

## 📋 概述

这是一个基于 **DeepSeek-V2 LLM** 的智能多agent系统，能够自动判断Android自动化任务应该用纯文本agent (T3A) 还是多模态agent (M3A) 来完成。

## 🚀 快速开始（5分钟）

### 1️⃣ 设置环境变量

```bash
# Windows PowerShell
$env:DEEPSEEK_API_KEY = "your-deepseek-api-key"

# 或者设置系统环境变量
setx DEEPSEEK_API_KEY "your-deepseek-api-key"
```

### 2️⃣ 导入和初始化

```python
from android_world.agents import infer
from android_world.agents import multi_agent_coordinator
from android_world.env import android_world_controller

# 初始化LLM
allocation_llm = infer.DeepSeekWrapper(temperature=0.1)
t3a_llm = infer.DeepSeekWrapper(temperature=0.3)
m3a_llm = infer.DeepSeekWrapper(temperature=0.3)

# 初始化环境和协调器
env = android_world_controller.AndroidWorldController()
coordinator = multi_agent_coordinator.MultiAgentCoordinator(
    env=env,
    allocation_llm=allocation_llm,
    t3a_llm=t3a_llm,
    m3a_llm=m3a_llm,
)
```

### 3️⃣ 执行任务

```python
# 自动分配并执行任务
result = coordinator.execute_task(
    task="What time is it?",
    max_steps=10,
)

# 查看结果
print(f"Success: {result.success}")
print(f"Agent Used: {result.selected_agent.upper()}")
print(f"Why: {result.allocation_decision.reasoning}")
```

## 📂 文件结构

```
android_world/agents/
├── allocation_agent.py              # Allocation Agent 实现
├── multi_agent_coordinator.py       # 协调器实现
├── multi_agent_example.py           # 完整使用示例
├── allocation_agent_test.py         # 单元测试
└── MULTI_AGENT_SYSTEM_README.md     # 详细文档
```

## 🎯 核心类和方法

### AllocationAgent

```python
from android_world.agents import allocation_agent

# 初始化
agent = allocation_agent.AllocationAgent(llm=llm_wrapper)

# 分配任务
decision = agent.allocate(task="你的任务描述")

# 查看决策
print(decision.use_m3a)              # 是否使用M3A
print(decision.confidence)           # 置信度 [0-1]
print(decision.reasoning)            # 决策理由
print(decision.task_classification)  # 任务分类
```

### MultiAgentCoordinator

```python
from android_world.agents import multi_agent_coordinator

# 初始化
coordinator = multi_agent_coordinator.MultiAgentCoordinator(
    env=env,
    allocation_llm=allocation_llm,
    t3a_llm=t3a_llm,
    m3a_llm=m3a_llm,
)

# 执行任务
result = coordinator.execute_task(task="任务")

# 查看历史
history = coordinator.get_execution_history()
allocation_hist = coordinator.get_allocation_history()

# 导出报告
coordinator.export_execution_report('report.json')
```

## 🔧 常见用法

### 场景1: 让系统自动决定使用哪个agent

```python
result = coordinator.execute_task(
    task="打开日历应用并查看明天的日程"
)
```

### 场景2: 强制使用特定agent进行调试

```python
# 强制使用T3A
result = coordinator.execute_task(
    task="打开设置",
    enforce_agent_selection='t3a'
)

# 强制使用M3A
result = coordinator.execute_task(
    task="截图并描述屏幕上的内容",
    enforce_agent_selection='m3a'
)
```

### 场景3: 处理复杂任务流程

```python
tasks = [
    "打开WhatsApp",
    "发送信息给John: 'Hello'",
    "检查收到的消息",
]

for task in tasks:
    result = coordinator.execute_task(task)
    if not result.success:
        print(f"Task failed: {task}")
        break
```

## 📊 结果分析

```python
result = coordinator.execute_task("Your task")

# 基本信息
print(f"成功: {result.success}")
print(f"使用的agent: {result.selected_agent}")

# 分配决策
decision = result.allocation_decision
print(f"使用M3A: {decision.use_m3a}")
print(f"置信度: {decision.confidence:.1%}")
print(f"分类: {decision.task_classification}")
print(f"理由: {decision.reasoning}")

# 性能指标
print(f"分配耗时: {result.allocation_time:.2f}s")
print(f"执行耗时: {result.execution_time:.2f}s")
print(f"总耗时: {result.allocation_time + result.execution_time:.2f}s")
```

## ✅ 测试

### 运行单元测试

```bash
python -m pytest android_world/agents/allocation_agent_test.py -v
```

### 运行示例

```bash
python android_world/agents/multi_agent_example.py
```

## 🎓 Allocation判断原理

系统通过以下特征判断任务类型：

**选择T3A的信号：**
- "打开"、"点击"、"输入"等简单操作
- 不需要识别UI元素位置
- 流程清晰、步骤明确

**选择M3A的信号：**
- "截图"、"描述"、"分析"等需要视觉的操作
- 需要识别/定位UI元素
- 涉及文档、图像识别
- 界面布局复杂、导航不清晰

## 🐛 调试技巧

### 查看LLM调用详情

```python
from android_world.agents import allocation_agent

agent = allocation_agent.AllocationAgent(llm=llm)
decision = agent.allocate("Your task")

# 查看历史
for entry in agent.get_allocation_history():
    print(f"Task: {entry['task']}")
    print(f"Response: {entry['llm_response']}")
    print(f"Decision: {entry['decision']}")
```

### 导出执行报告

```python
coordinator.export_execution_report('debug_report.json')
```

## ⚠️ 常见问题

**Q: 如何设置不同的temperature?**
```python
allocation_llm = infer.DeepSeekWrapper(temperature=0.1)  # 保守
t3a_llm = infer.DeepSeekWrapper(temperature=0.5)         # 平衡
m3a_llm = infer.DeepSeekWrapper(temperature=0.7)         # 创意
```

**Q: 如何增加max_steps?**
```python
result = coordinator.execute_task(
    task="Complex task",
    max_steps=20  # 默认是10
)
```

**Q: 如何手动强制使用某个agent?**
```python
result = coordinator.execute_task(
    task="Your task",
    enforce_agent_selection='m3a'  # 或 't3a'
)
```

## 📝 完整示例

```python
from android_world.agents import infer, multi_agent_coordinator
from android_world.env import android_world_controller

# 1. 初始化
llm = infer.DeepSeekWrapper(temperature=0.3)
env = android_world_controller.AndroidWorldController()
coordinator = multi_agent_coordinator.MultiAgentCoordinator(
    env=env,
    allocation_llm=infer.DeepSeekWrapper(temperature=0.1),
    t3a_llm=llm,
    m3a_llm=llm,
)

# 2. 执行任务
result = coordinator.execute_task("打开calendar应用")

# 3. 查看结果
print(f"✓ 完成" if result.success else "✗ 失败")
print(f"Agent: {result.selected_agent}")
print(f"理由: {result.allocation_decision.reasoning}")

# 4. 导出报告
coordinator.export_execution_report('report.json')
```

## 🔗 相关文件

- 详细文档: [MULTI_AGENT_SYSTEM_README.md](./MULTI_AGENT_SYSTEM_README.md)
- 完整示例: [multi_agent_example.py](./multi_agent_example.py)
- 单元测试: [allocation_agent_test.py](./allocation_agent_test.py)

## 📞 支持

如有问题，请查看详细文档或运行单元测试。
