# 多Agent系统快速参考卡

## 🚀 一句话总结
在你的运行命令中，把 `--agent_name=t3a_deepseek` 改为 `--agent_name=multi_agent_auto` 即可

## 📋 你的原始命令
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=t3a_deepseek --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\Undergraduate\0\item\android_world\output"
```

## ✅ 改为多agent系统（推荐）
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\Undergraduate\0\item\android_world\output"
```

## 🎯 常用agent选项

| agent_name | 说明 | 何时使用 |
|------------|------|--------|
| `t3a_deepseek` | 纯文本agent | 简单任务 |
| `m3a_deepseek` | 多模态agent | 需要截图 |
| **`multi_agent_auto`** | **自动选择** | **推荐！** |

## 🔧 常用参数组合

### 快速测试
```bash
--agent_name=multi_agent_auto --tasks=ContactsAddContact
```

### 多个任务
```bash
--agent_name=multi_agent_auto \
--tasks=ContactsAddContact,CalendarAddEvent,SettingsSetBrightness
```

### 调整LLM
```bash
--agent_name=multi_agent_auto \
--allocation_temperature=0.1 \
--agent_temperature=0.5
```

### 完整测试
```bash
--agent_name=multi_agent_auto \
--suite_family=android \
--n_task_combinations=2
```

## 📊 运行日志示例

```
Starting multi-agent eval with allocation_temp=0.1, agent_temp=0.3
MultiAgent step 1: Add a contact named John Doe
[Allocation] T3A (confidence: 92%, classification: text)
Task result: SUCCESS
MultiAgent step 2: Take a screenshot and describe the UI
[Allocation] M3A (confidence: 88%, classification: visual)
Task result: SUCCESS
```

## 📁 结果文件位置

```
your_output_path/run_[timestamp]/
├── results.json              # 任务结果
├── allocation_report.json    # 分配决策（重要！）
└── checkpoints.pkl          # 检查点
```

## 🔍 查看allocation决策

```bash
# Windows PowerShell
Get-Content "E:\output\run_*\allocation_report.json" | ConvertFrom-Json | ConvertTo-Json

# Linux/Mac
cat output/run_*/allocation_report.json | jq
```

## ⚡ 一键命令

### 基础（最简单）
```bash
python run.py --agent_name=multi_agent_auto --tasks=ContactsAddContact --output_path="E:\output"
```

### 标准（推荐）
```bash
python run.py --perform_emulator_setup=False --console_port=5554 --agent_name=multi_agent_auto --suite_family=android --tasks=ContactsAddContact --output_path="E:\output"
```

### 完整（所有选项）
```bash
python run.py \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --agent_name=multi_agent_auto \
  --allocation_temperature=0.1 \
  --agent_temperature=0.3 \
  --suite_family=android \
  --n_task_combinations=1 \
  --tasks=ContactsAddContact,CalendarAddEvent \
  --output_path="E:\output"
```

## 🌡️ Temperature参数速查

| 值 | 特性 | 使用场景 |
|----|------|--------|
| 0.1 | 保守 | allocation（推荐） |
| 0.3 | 平衡 | 一般任务（推荐） |
| 0.5 | 均衡 | 需要多样性 |
| 0.7 | 创意 | 复杂推理 |

## ✨ 多agent vs 单agent

### 单agent（T3A）
```bash
--agent_name=t3a_deepseek
```
- ✓ 快速
- ✗ 不能处理视觉任务

### 单agent（M3A）
```bash
--agent_name=m3a_deepseek
```
- ✓ 功能全面
- ✗ 每个任务都用视觉，浪费资源

### 多agent（推荐）⭐
```bash
--agent_name=multi_agent_auto
```
- ✓ 自动选择最优agent
- ✓ 效率最高
- ✓ 可追踪决策过程

## 🐛 常见问题速答

**Q: 会不会变慢？**
A: 只增加分配时间 < 1秒，总体更快

**Q: 如何禁用多agent？**
A: 改回 `--agent_name=t3a_deepseek`

**Q: allocation报告在哪里？**
A: `output/run_[timestamp]/allocation_report.json`

**Q: 如何看LLM是怎么决策的？**
A: 查看allocation报告的 `reasoning` 字段

**Q: 可以修改决策逻辑吗？**
A: 编辑 `android_world/agents/allocation_agent.py` 中的 `ALLOCATION_PROMPT_TEMPLATE`

## 📞 文件位置

| 文件 | 位置 | 说明 |
|------|------|------|
| 主运行脚本 | `run.py` | 已更新 |
| 多agent脚本 | `run_multi_agent.py` | 可选 |
| 协调器 | `android_world/agents/multi_agent_coordinator.py` | 核心 |
| Allocation | `android_world/agents/allocation_agent.py` | 决策逻辑 |
| 详细文档 | `RUN_GUIDE.md` | 本目录 |

## 🎓 学习路径

1. **快速开始** → 改 `--agent_name=multi_agent_auto` 运行
2. **查看结果** → 打开 `allocation_report.json`
3. **调整参数** → 改 `allocation_temperature`
4. **深入了解** → 读 `RUN_GUIDE.md`
5. **自定义** → 编辑 `allocation_agent.py`

---

**TL;DR:** `--agent_name=t3a_deepseek` → `--agent_name=multi_agent_auto` 🚀
