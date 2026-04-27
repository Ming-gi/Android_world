# 基于Qwen的多智能体系统指南

你现在拥有的多智能体系统使用**阿里千问(Qwen)** LLM来进行 agent 选择和任务执行。

## 系统架构

```
任务输入
   ↓
[Allocation Agent - Qwen Turbo]
   ↓ (判断任务类型)
   ├→ 需要视觉理解 → M3A with Qwen VL-Plus
   └→ 纯文本操作  → T3A with Qwen Turbo
   ↓
任务执行 & 结果
```

## 使用方式

### 基本命令
```bash
python run.py \
  --agent_name=multi_agent_auto \
  --tasks=ContactsAddContact \
  --output_path=E:\output
```

### 需要设置的环境变量
```bash
# 设置Qwen API密钥
set QWEN_API_KEY=your-qwen-api-key
```

### 完整命令示例
```bash
python run.py \
  --agent_name=multi_agent_auto \
  --perform_emulator_setup=False \
  --console_port=5554 \
  --suite_family=android \
  --tasks=ContactsAddContact,EmailCompose \
  --output_path=E:\output \
  --qwen_api_key=your-qwen-api-key
```

## 模型配置说明

| 角色 | 模型 | 用途 |
|------|------|------|
| **Allocation Agent** | `qwen-turbo` | 判断任务是否需要视觉理解 |
| **T3A Agent** | `qwen-turbo` | 纯文本任务执行 |
| **M3A Agent** | `qwen3-vl-plus` | 需要视觉的任务执行 |

## 温度参数调整

```bash
# 降低分配温度 = 决策更保守、更确定
--allocation_temperature=0.1

# 提高执行温度 = 生成结果更多样化
--agent_temperature=0.5
```

## 控制台输出示例

当系统运行时，会显示每个任务的 agent 选择决策：

```
[Allocation Decision] Selected: M3A(Qwen VL)
  Confidence: 92.3%
  Classification: visual
  Reasoning: Task requires visual understanding of UI elements...

[Allocation Decision] Selected: T3A(Qwen Turbo)
  Confidence: 87.5%
  Classification: text
  Reasoning: Task can be completed with text-based commands...
```

## 对比其他选项

| 选项 | LLM | 说明 |
|------|-----|------|
| `--agent_name=t3a_qwen` | Qwen Turbo | 固定使用纯文本 agent |
| `--agent_name=m3a_qwen` | Qwen VL-Plus | 固定使用多模态 agent |
| `--agent_name=multi_agent_auto` | **Qwen自动选择** | ✅ 自动为每个任务选择最优 |

## 常见问题

### Q: 如何查看所有分配决策的历史记录？
**A:** 检查输出目录中的 `allocation_report.json`：
```
output_path/run_[timestamp]/allocation_report.json
```

### Q: Qwen API 密钥在哪里获取？
**A:** 登录 [阿里云控制台](https://bailian.console.aliyun.com/)，在 DashScope 中生成 API 密钥。

### Q: 为什么某个任务选择了 T3A 而不是 M3A？
**A:** 查看 `allocation_report.json` 中的 `reasoning` 字段，了解 Qwen 的决策理由。

### Q: 如何强制使用特定的 agent？
**A:** 使用单个 agent 选项：
```bash
# 固定使用纯文本
python run.py --agent_name=t3a_qwen --tasks=ContactsAddContact

# 固定使用多模态
python run.py --agent_name=m3a_qwen --tasks=ContactsAddContact
```

## 性能建议

- **allocation_temperature**: 保持 0.1-0.3 之间，分配决策需要一致性
- **agent_temperature**: 可以设置 0.3-0.7，任务执行可以有一定创意
- **模型选择**: Qwen-turbo 速度快，qwen3-vl-plus 能力强但速度慢

## 快速命令

### PowerShell
```powershell
$env:QWEN_API_KEY = "your-qwen-api-key"
python run.py --agent_name=multi_agent_auto --tasks=ContactsAddContact --output_path=E:\output
```

### CMD
```cmd
set QWEN_API_KEY=your-qwen-api-key
python run.py --agent_name=multi_agent_auto --tasks=ContactsAddContact --output_path=E:\output
```

## 查看分配报告

### Python
```python
import json

with open('output_path/run_[timestamp]/allocation_report.json') as f:
    report = json.load(f)
    
for entry in report['execution_history']:
    print(f"Task: {entry['task']}")
    print(f"  Agent: {entry['selected_agent']}")
    print(f"  Confidence: {entry['allocation_decision']['confidence']:.1%}")
    print(f"  Classification: {entry['allocation_decision']['task_classification']}")
```

### PowerShell
```powershell
$report = Get-Content 'output_path/run_[timestamp]/allocation_report.json' | ConvertFrom-Json

$report.execution_history | ForEach-Object {
    Write-Host "Task: $($_.task)" -ForegroundColor Yellow
    Write-Host "  Agent: $($_.selected_agent)" -ForegroundColor Cyan
    Write-Host "  Confidence: $($_.allocation_decision.confidence)" -ForegroundColor Green
}
```
