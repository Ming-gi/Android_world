#!/bin/bash
# Multi-Agent System Command Reference
# 多Agent系统命令参考

# =============================================================================
# 方案1: 使用 run.py + multi_agent_auto (推荐 - 最简单)
# =============================================================================

# 基础命令（只改一个参数）
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\output"

# 多个任务
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact,CalendarAddEvent,SettingsSetBrightness \
  --output_path="E:\output"

# 调整LLM温度
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto \
  --allocation_temperature=0.1 \
  --agent_temperature=0.5 \
  --tasks=ContactsAddContact \
  --output_path="E:\output"

# =============================================================================
# 方案2: 使用 run_multi_agent.py (专用脚本)
# =============================================================================

# 基础使用
python run_multi_agent.py --perform_emulator_setup=False --console_port=5554 \
  --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\output"

# 调整最大步数
python run_multi_agent.py --perform_emulator_setup=False --console_port=5554 \
  --max_steps_per_task=50 \
  --tasks=ContactsAddContact \
  --output_path="E:\output"

# =============================================================================
# 对比: 原始vs更新
# =============================================================================

# 原始 (T3A Only)
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=t3a_deepseek --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\output"

# 更新后 (Multi-Agent Auto) ← 推荐
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\output"

# =============================================================================
# 常用参数速查
# =============================================================================

# 参数名 | 默认值 | 说明
# --agent_name | m3a_gpt4v | Agent选择（使用multi_agent_auto）
# --allocation_temperature | 0.1 | Allocation温度（越低越保守）
# --agent_temperature | 0.3 | 执行温度
# --tasks | None | 任务列表（逗号分隔）
# --suite_family | android_world | 测试套件
# --n_task_combinations | 1 | 每个任务的组合数
# --console_port | 5554 | 设备端口
# --output_path | ~/android_world/runs | 输出路径

# =============================================================================
# 快速命令片段 (快速复制)
# =============================================================================

# 最小化（最快运行）
python run.py --agent_name=multi_agent_auto --tasks=ContactsAddContact --output_path="E:\output"

# 标准配置（推荐）
python run.py --perform_emulator_setup=False --console_port=5554 --agent_name=multi_agent_auto --suite_family=android --tasks=ContactsAddContact --output_path="E:\output"

# 完整配置
python run.py --perform_emulator_setup=False --console_port=5554 --agent_name=multi_agent_auto --allocation_temperature=0.1 --agent_temperature=0.3 --suite_family=android --n_task_combinations=1 --tasks=ContactsAddContact,CalendarAddEvent --output_path="E:\output"

# =============================================================================
# 调试命令
# =============================================================================

# 查看allocation报告 (PowerShell)
Get-Content "E:\output\run_*\allocation_report.json" | ConvertFrom-Json

# 查看任务结果 (PowerShell)
Get-Content "E:\output\run_*\results.json" | ConvertFrom-Json

# 列出所有运行 (PowerShell)
Get-ChildItem "E:\output" -Directory | Sort-Object Name -Descending | Select-Object -First 5

# =============================================================================
# 批量运行脚本示例 (PowerShell)
# =============================================================================

$tasks = @("ContactsAddContact", "CalendarAddEvent", "SettingsSetBrightness")
foreach ($task in $tasks) {
    Write-Host "Running: $task"
    python run.py `
      --perform_emulator_setup=False `
      --console_port=5554 `
      --agent_name=multi_agent_auto `
      --tasks=$task `
      --output_path="E:\output\$task"
}

# =============================================================================
# 代理选择参考
# =============================================================================

# Agent名称 | 说明 | 何时使用
# t3a_deepseek | T3A (纯文本) | 简单文本任务
# m3a_deepseek | M3A (多模态) | 需要截图的任务
# multi_agent_auto | 多Agent自动选择 | ⭐ 推荐，所有情况

# =============================================================================
# 温度值速查
# =============================================================================

# 温度 | 特性 | 用途
# 0.0 | 确定性 | 不推荐，太严格
# 0.1 | 非常保守 | Allocation (推荐)
# 0.3 | 平衡 | 一般任务 (推荐)
# 0.5 | 均衡创意 | 需要多样性
# 0.7 | 创意 | 复杂推理
# 1.0 | 随机 | 不推荐，太随意

# =============================================================================
# 输出文件位置
# =============================================================================

# 输出目录结构:
# E:\output\
# └── run_20260122T120000\
#     ├── results.json              # 任务结果
#     ├── allocation_report.json    # 分配决策报告
#     └── checkpoints.pkl           # 检查点

# =============================================================================
# 常见错误排查
# =============================================================================

# 错误: ImportError: cannot import name 'multi_agent_coordinator'
# 解决: 确保 allocation_agent.py 和 multi_agent_coordinator.py 在 android_world/agents/

# 错误: DEEPSEEK_API_KEY not set
# 解决: $env:DEEPSEEK_API_KEY = "your-key"

# 错误: Agent 'xxx' not found
# 解决: 使用有效的agent_name，如 multi_agent_auto

# =============================================================================
# 提示和技巧
# =============================================================================

# 💡 一键改动: t3a_deepseek → multi_agent_auto
# 💡 保存常用命令到脚本文件便于重用
# 💡 定期检查 allocation_report.json 了解决策过程
# 💡 使用 --n_task_combinations=2 测试多次运行的一致性
# 💡 比较不同温度值的效果来优化配置

# =============================================================================

echo "多Agent系统命令参考已加载！"
echo "推荐: 改一个参数 --agent_name=t3a_deepseek → --agent_name=multi_agent_auto"
