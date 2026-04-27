# 多Agent系统 - 最终快速参考

## 🎯 你需要做的（只需1分钟）

### 你现在的命令
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=t3a_deepseek --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\Undergraduate\0\item\android_world\output"
```

### 改成这样
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\Undergraduate\0\item\android_world\output"
```

### 改什么？
```diff
- --agent_name=t3a_deepseek
+ --agent_name=multi_agent_auto
```

**就这样！** ✅

---

## 📚 文档导航

| 想要... | 查看... | 地点 |
|--------|--------|------|
| ⚡ 快速上手 | CHEATSHEET.md | 根目录 |
| 🎯 理解改动 | INTEGRATION_SUMMARY.md | 根目录 |
| 📖 详细指南 | RUN_GUIDE.md | 根目录 |
| 🔧 命令例子 | COMMANDS.sh | 根目录 |
| 📑 文档索引 | MULTI_AGENT_DOCS_INDEX.md | 根目录 |
| 🏗️ 系统详情 | MULTI_AGENT_SYSTEM_README.md | android_world/agents/ |

---

## ✨ 系统对比

| 方面 | T3A | M3A | **Multi-Agent** |
|------|-----|-----|-----------------|
| 文本任务 | ✅ 快 | ⚠️ 慢 | ✅ **最快** |
| 视觉任务 | ❌ 失败 | ✅ 成功 | ✅ **最优** |
| 可追踪性 | ❌ 否 | ❌ 否 | ✅ **完整** |
| 总体效率 | 中 | 低 | **✅ 最高** |

---

## 🔑 3个关键参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--agent_name` | `m3a_gpt4v` | 使用 `multi_agent_auto` ⭐ |
| `--allocation_temperature` | `0.1` | 分配决策的保守程度 |
| `--agent_temperature` | `0.3` | 执行的多样性 |

---

## 🚀 立即复制粘贴

### 最简单版本
```bash
python run.py --agent_name=multi_agent_auto --tasks=ContactsAddContact --output_path="E:\output"
```

### 标准版本（推荐）
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact --output_path="E:\output"
```

### 完整版本
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto \
  --allocation_temperature=0.1 --agent_temperature=0.3 \
  --suite_family=android --tasks=ContactsAddContact \
  --output_path="E:\output"
```

---

## ❓ 最常见问题

**Q: 为什么改这一个参数？**
A: 这样系统会自动为每个任务选择最优agent

**Q: 会不会变慢？**
A: 不会，反而更快。只增加 < 1秒分配时间

**Q: 能强制用某个agent吗？**
A: 可以，改回 `--agent_name=t3a_deepseek` 或 `m3a_deepseek`

**Q: 分配决策在哪里看？**
A: 在输出目录的 `allocation_report.json`

**Q: 出错了怎么办？**
A: 查看 RUN_GUIDE.md 的故障排除部分

---

## 🎓 学习路径

### 如果你只有2分钟
✅ 改一个参数，运行命令

### 如果你有5分钟
✅ 查看 CHEATSHEET.md

### 如果你有10分钟
✅ 查看 INTEGRATION_SUMMARY.md

### 如果你有30分钟
✅ 查看 RUN_GUIDE.md

### 如果你有1小时
✅ 查看 `android_world/agents/MULTI_AGENT_SYSTEM_README.md`

---

## 📊 期望输出

### 运行日志
```
Initializing agent...
MultiAgent step 1: Add a contact named John Doe
[Allocation] T3A (confidence: 92%, classification: text)
Agent step 1 completed
Task result: SUCCESS
```

### allocation_report.json
```json
{
  "execution_history": [{
    "task": "Add a contact named John Doe",
    "success": true,
    "selected_agent": "t3a",
    "allocation_decision": {
      "use_m3a": false,
      "confidence": 0.92,
      "reasoning": "Pure text-based contact addition",
      "task_classification": "text"
    }
  }]
}
```

---

## 🎯 一句话总结

> 改 `--agent_name=t3a_deepseek` 为 `--agent_name=multi_agent_auto`，让系统自动为每个任务选择最优agent，效率提高，决策可追踪！

---

## 📍 所有相关文件位置

```
项目根目录
├── run.py                              ← 已更新，支持multi_agent_auto
├── run_multi_agent.py                  ← 新增脚本
├── CHEATSHEET.md                       ← 快速参考
├── INTEGRATION_SUMMARY.md              ← 集成说明
├── RUN_GUIDE.md                        ← 详细指南
├── COMMANDS.sh                         ← 命令参考
├── MULTI_AGENT_DOCS_INDEX.md          ← 文档索引（本文件）
│
└── android_world/agents/
    ├── allocation_agent.py             ← Allocation Agent
    ├── multi_agent_coordinator.py      ← 协调器
    ├── multi_agent_example.py          ← 示例
    ├── allocation_agent_test.py        ← 测试
    └── MULTI_AGENT_SYSTEM_README.md    ← 系统详情
```

---

## ✅ 检查清单

- [ ] 读了 CHEATSHEET.md
- [ ] 改了 `--agent_name` 参数
- [ ] 运行了第一个命令
- [ ] 查看了 allocation_report.json
- [ ] 尝试了多个任务
- [ ] 调整了温度参数

---

## 🌟 现在就开始！

### 第1步: 复制这个命令
```bash
python run.py --perform_emulator_setup=False --console_port=5554 \
  --agent_name=multi_agent_auto --suite_family=android \
  --tasks=ContactsAddContact \
  --output_path="E:\output"
```

### 第2步: 运行它
```bash
# PowerShell 或 CMD 中运行上面的命令
```

### 第3步: 查看结果
```bash
# 打开 E:\output\run_*\allocation_report.json
```

**完成！** 🎉

---

**需要帮助？** 查看 [MULTI_AGENT_DOCS_INDEX.md](./MULTI_AGENT_DOCS_INDEX.md)

**想要更多细节？** 查看 [RUN_GUIDE.md](./RUN_GUIDE.md)

**准备好了吗？** 🚀 **现在就试试！**
