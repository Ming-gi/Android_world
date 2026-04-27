# 多Agent系统运行指南

## 概述

基于你现有的运行方式，我提供了两种方法来使用多agent系统：

### 方法1️⃣: 直接使用 `run.py` (推荐)
### 方法2️⃣: 使用专用脚本 `run_multi_agent.py`

---

## 方法1: 使用 `run.py` + `multi_agent_auto` agent

### 基础命令

```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\Undergraduate\0\item\android_world\output"
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--agent_name=multi_agent_auto` | **使用多agent系统** | m3a_gpt4v |
| `--allocation_temperature` | allocation LLM温度（0.1=保守） | 0.1 |
| `--agent_temperature` | T3A/M3A LLM温度 | 0.3 |

### 常用命令示例

**场景1: 单个任务**
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --tasks=ContactsAddContact \
  --output_path="E:\output"
```

**场景2: 多个任务**
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --tasks=ContactsAddContact,CalendarAddEvent,SettingsSetBrightness \
  --output_path="E:\output"
```

**场景3: 调整LLM温度**
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --allocation_temperature=0.2 \
  --agent_temperature=0.5 \
  --tasks=ContactsAddContact \
  --output_path="E:\output"
```

**场景4: 完整的测试套件**
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --suite_family=android \
  --n_task_combinations=2 \
  --output_path="E:\output"
```

---

## 方法2: 使用 `run_multi_agent.py` (独立脚本)

如果你想要一个专门优化的多agent运行脚本：

```bash
python run_multi_agent.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\output"
```

### 额外参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--allocation_temperature` | Allocation LLM温度 | 0.1 |
| `--agent_temperature` | 执行agent温度 | 0.3 |
| `--max_steps_per_task` | 每个任务最大步数 | 30 |
| `--export_allocation_report` | 是否导出决策报告 | true |

---

## 运行效果对比

### 你现在的运行方式（单agent）
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=t3a_deepseek \
  --tasks=ContactsAddContact \
  --output_path="E:\output"
```
✓ 始终使用 T3A（纯文本）
✓ 简单，但不适合需要视觉理解的任务

### 多agent系统（自动分配）
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --tasks=ContactsAddContact \
  --output_path="E:\output"
```
✓ 自动判断每个任务是否需要视觉
✓ 智能选择 T3A 或 M3A
✓ 更好的任务适配性

---

## 环境变量

确保设置了 DeepSeek API 密钥：

```bash
# Windows PowerShell
$env:DEEPSEEK_API_KEY = "your-deepseek-api-key"

# Windows CMD
set DEEPSEEK_API_KEY=your-deepseek-api-key

# Linux/Mac
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

---

## 查看结果

### 运行日志
```
[Allocation] T3A (confidence: 90%, classification: text)
Task: ContactsAddContact - SUCCESS
```

### 输出目录结构
```
output/
├── run_20260122T120000/
│   ├── results.json          # 每个任务的结果
│   ├── allocation_report.json # 分配决策报告
│   └── checkpoints.pkl       # 检查点
```

### allocation_report.json 示例
```json
{
  "coordinator_name": "MultiAgentCoordinator",
  "execution_history": [
    {
      "task": "Add a contact named John",
      "success": true,
      "selected_agent": "t3a",
      "allocation_decision": {
        "use_m3a": false,
        "confidence": 0.95,
        "reasoning": "Pure text-based contact creation task",
        "task_classification": "text"
      },
      "allocation_time": 0.23,
      "execution_time": 8.45
    }
  ]
}
```

---

## 性能对比

### 从你的命令迁移

**之前:**
```bash
python run.py --agent_name=t3a_deepseek --tasks=ContactsAddContact
```

**之后（推荐）:**
```bash
python run.py --agent_name=multi_agent_auto --tasks=ContactsAddContact
```

**优势:**
- ✅ 自动选择最合适的agent
- ✅ 对于纯文本任务，性能与T3A相同
- ✅ 对于视觉任务，性能更好
- ✅ 完整的决策可追踪性

---

## 常见问题

### Q1: 多agent系统会变慢吗？
**A:** 只会增加分配时间（通常 < 1秒）。对于纯文本任务，执行速度与T3A相同。

### Q2: 如何强制使用特定agent？
**A:** 继续使用原来的命令：
```bash
python run.py --agent_name=t3a_deepseek   # 强制T3A
python run.py --agent_name=m3a_deepseek   # 强制M3A
```

### Q3: 如何调试allocation决策？
**A:** 运行后查看 `allocation_report.json`:
```bash
cat output/run_*/allocation_report.json
```

### Q4: 可以并行运行多个任务吗？
**A:** 暂不支持。当前每次运行处理一个任务序列。

### Q5: 如何修改temperature参数？
**A:** 使用命令行参数：
```bash
python run.py \
  --agent_name=multi_agent_auto \
  --allocation_temperature=0.1 \
  --agent_temperature=0.5 \
  --tasks=ContactsAddContact
```

---

## 高级用法

### 批量运行脚本

创建 `run_batch.sh`:
```bash
#!/bin/bash

TASKS=(
  "ContactsAddContact"
  "CalendarAddEvent"
  "SettingsSetBrightness"
  "NotesAddNote"
)

for task in "${TASKS[@]}"; do
  echo "Running task: $task"
  python run.py \
    --perform_emulator_setup=False \
    --console_port=5554 \
    --agent_name=multi_agent_auto \
    --tasks=$task \
    --output_path="E:\output\$task"
done
```

### 导出所有报告

```bash
# 合并所有allocation报告
python -c "
import json
import glob

reports = []
for file in glob.glob('E:\output\*/allocation_report.json'):
    with open(file) as f:
        reports.append(json.load(f))

with open('E:\output\combined_report.json', 'w') as f:
    json.dump({'reports': reports}, f, indent=2)
"
```

---

## 排查问题

### 问题：ImportError: cannot import name 'multi_agent_coordinator'
**解决:** 确保 `multi_agent_coordinator.py` 存在于 `android_world/agents/` 目录

### 问题：DEEPSEEK_API_KEY not set
**解决:** 设置环境变量
```bash
$env:DEEPSEEK_API_KEY = "your-key"
```

### 问题：Agent选择错误
**解决:** 查看allocation决策：
```bash
python -c "
import json
with open('output/run_*/allocation_report.json') as f:
    data = json.load(f)
    for entry in data['execution_history']:
        print(f\"Task: {entry['task']}\")
        print(f\"Agent: {entry['selected_agent']}\")
        print(f\"Reasoning: {entry['allocation_decision']['reasoning']}\")
        print()
"
```

---

## 总结

| 方法 | 命令 | 适用场景 |
|------|------|--------|
| 纯文本 | `--agent_name=t3a_deepseek` | 简单文本任务 |
| 多模态 | `--agent_name=m3a_deepseek` | 需要视觉理解 |
| **多agent自动** | `--agent_name=multi_agent_auto` | **复杂混合任务** ⭐ |

**推荐：** 使用 `multi_agent_auto` 获得最佳的任务适配性！
