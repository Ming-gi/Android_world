# 多Agent任务分配系统

## 概述

这是一个多agent系统，使用 **DeepSeek-V2 LLM** 作为allocation agent来智能判断任务应该用 **T3A（纯文本agent）** 还是 **M3A（多模态agent）** 来完成。

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                     多Agent系统                              │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐   │
│  │         AllocationAgent (DeepSeek-V2)               │   │
│  │  根据任务特征判断是否需要视觉理解                      │   │
│  └──────────────────┬──────────────────────────────────┘   │
│                     │                                       │
│          ┌──────────┴──────────┐                            │
│          ▼                     ▼                            │
│  ┌──────────────┐      ┌──────────────┐                    │
│  │   T3A Agent  │      │   M3A Agent  │                    │
│  │  (纯文本)    │      │  (多模态)    │                    │
│  │ DeepSeek LLM │      │ DeepSeek LLM │                    │
│  └──────────────┘      └──────────────┘                    │
│          │                     │                            │
│          └──────────┬──────────┘                            │
│                     ▼                                       │
│            ┌─────────────────┐                             │
│            │ Android Device  │                             │
│            │   / Emulator    │                             │
│            └─────────────────┘                             │
└─────────────────────────────────────────────────────────────┘
```

## 核心组件

### 1. AllocationAgent
- **文件**: `allocation_agent.py`
- **功能**: 分析任务描述，判断是否需要视觉理解
- **LLM**: DeepSeek-V2（通过 `infer.DeepSeekWrapper`）
- **输出**: `AllocationDecision` - 包含选择的agent、置信度、分类和推理

### 2. MultiAgentCoordinator
- **文件**: `multi_agent_coordinator.py`
- **功能**: 协调allocation agent和执行agents
- **职责**:
  - 调用allocation agent做决策
  - 初始化和管理T3A/M3A agents
  - 执行选定的agent并返回结果
  - 维护执行历史

### 3. DeepSeek Wrapper
- **文件**: `infer.py` 中的 `DeepSeekWrapper` 类
- **特性**:
  - 支持纯文本预测
  - 支持多模态（文本+图片）
  - OpenAI SDK兼容
  - 自动重试机制

## 使用方式

### 基础示例

```python
from android_world.agents import infer
from android_world.agents import multi_agent_coordinator
from android_world.env import android_world_controller

# 1. 初始化LLM
allocation_llm = infer.DeepSeekWrapper(
    model_name='deepseek-chat',
    temperature=0.1,
)

t3a_llm = infer.DeepSeekWrapper(
    model_name='deepseek-chat',
    temperature=0.3,
)

m3a_llm = infer.DeepSeekWrapper(
    model_name='deepseek-chat',
    temperature=0.3,
)

# 2. 初始化环境
env = android_world_controller.AndroidWorldController()

# 3. 创建协调器
coordinator = multi_agent_coordinator.MultiAgentCoordinator(
    env=env,
    allocation_llm=allocation_llm,
    t3a_llm=t3a_llm,
    m3a_llm=m3a_llm,
)

# 4. 执行任务
result = coordinator.execute_task(
    task="What is my current Wi-Fi status?",
    max_steps=10,
)

print(f"Success: {result.success}")
print(f"Selected Agent: {result.selected_agent}")
print(f"Reasoning: {result.allocation_decision.reasoning}")
```

### 强制使用特定Agent

```python
# 强制使用T3A
result = coordinator.execute_task(
    task="Open the settings app",
    enforce_agent_selection='t3a',
)

# 强制使用M3A
result = coordinator.execute_task(
    task="Take a screenshot and describe the UI",
    enforce_agent_selection='m3a',
)
```

## Allocation判断逻辑

### 选择T3A的场景
- 纯文本操作（输入文字、点击按钮）
- 简单导航
- 不需要视觉元素识别的任务
- 结构清晰的工作流

### 选择M3A的场景
- 需要视觉理解屏幕布局
- 复杂的视觉元素检测
- 需要OCR或文档分析
- 不确定的UI导航
- 需要截图分析

## 环境变量配置

```bash
# DeepSeek API配置
export DEEPSEEK_API_KEY="your-deepseek-api-key"

# 可选：如果使用其他LLM作为备选
export OPENAI_API_KEY="your-openai-api-key"
export GCP_API_KEY="your-gcp-api-key"
```

## 返回结果结构

```python
@dataclass
class MultiAgentResult:
    success: bool                           # 任务是否成功完成
    selected_agent: str                     # 't3a' 或 'm3a'
    allocation_decision: AllocationDecision # 分配决策详情
    agent_result: AgentInteractionResult    # agent执行结果
    allocation_time: float                  # 分配耗时（秒）
    execution_time: float                   # 执行耗时（秒）
    metadata: dict                          # 额外元数据
```

## AllocationDecision结构

```python
@dataclass
class AllocationDecision:
    use_m3a: bool                    # 是否使用M3A
    confidence: float                # 置信度 [0, 1]
    reasoning: str                   # 决策理由
    task_classification: str         # 任务分类 (visual/text/mixed/other)
```

## 历史和报告

### 查看执行历史
```python
# 获取所有执行记录
execution_history = coordinator.get_execution_history()

# 获取allocation决策历史
allocation_history = coordinator.get_allocation_history()

# 重置历史
coordinator.reset_history()
```

### 导出执行报告
```python
# 导出为JSON格式报告
coordinator.export_execution_report('report.json')
```

## 测试

运行单元测试：
```bash
python -m pytest android_world/agents/allocation_agent_test.py -v
```

## 示例脚本

参考 `multi_agent_example.py` 文件查看完整的使用示例。

## 性能特性

- **智能分配**: 基于LLM的任务分析，准确度高
- **灵活选择**: 支持强制agent选择，便于调试和实验
- **完整追踪**: 记录所有决策和执行过程
- **错误处理**: 自动重试和降级机制
- **性能监测**: 详细的时间统计

## 注意事项

1. **API配额**: 确保DeepSeek API有足够配额
2. **网络连接**: 需要稳定的网络连接到DeepSeek API
3. **Device状态**: 确保Android设备/模拟器正常连接
4. **LLM选择**: M3A需要支持vision的LLM（DeepSeek/GPT-4V等）

## 扩展建议

1. 可以添加更多的allocation策略
2. 可以集成其他LLM模型
3. 可以添加动态学习allocation规则
4. 可以实现allocation结果缓存优化速度
