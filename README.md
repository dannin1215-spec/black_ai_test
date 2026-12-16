# verify-bug — AI 黑盒 Bug 验收技能（Modlib Work）

拿不到源码、只有测试站点/测试包时，把"开发说修好了，测试再操作一遍"交给 AI：
读取 Bug 清单 → 驱动浏览器逐条黑盒复现 → 采集证据（DOM 快照 / 截图 / 运行时状态）→ 生成带证据的验收报告。

灵感来自公众号文章《如何提高 Bug 回归验证效率》（源码分析方案 Check Bug），本技能是其**黑盒版**：证据来源不是代码，而是运行时行为。

## 四态结论

| 标记 | 含义 |
|------|------|
| ✅ 通过 | 现象消失 / 行为符合预期（有证据） |
| ❌ 未通过 | 现象仍存在 / 新行为不符（有证据） |
| 🟡 部分/待确认 | 部分场景通过，或实测与清单状态矛盾 |
| ⛔ 无法验证 | 被登录墙 / IP / 数据 / 环境阻塞（写明所需前置） |

⛔ 不是失败，是诚实的边界：宁可留给人工补验，不给没有证据的结论。

## 安装

复制到 Modlib Work 的技能发现目录任一位置：

```bash
# 用户级（所有项目可用）
mkdir -p ~/.agents/skills && cp -r verify-bug ~/.agents/skills/

# 或项目级（仅当前项目）
mkdir -p .agents/skills && cp -r verify-bug .agents/skills/
```

重启会话后，输入 `/` 即可看到 `verify-bug`，或用 `/verify-bug <需求>` 显式调用；自然语言提到"bug 验收 / 回归验证 / 修复验证"或直接发 Bug 清单 + 测试网址也会自动触发。

## 使用

```
/verify-bug 帮我验收这份bug清单，清单在 ~/Downloads/web端的bug列表.xlsx，站点是 https://xxx
```

流程：

1. **读清单**：`scripts/extract_bug_xlsx.py` 解析 xlsx（文本 + DISPIMG 内嵌截图导出，仅依赖 Python 标准库）；也支持 Markdown/文本清单及 Jira/禅道 MCP 拉取；
2. **定策略**：按清单状态决定验证目标（`已修复待验证`→验预期；`拒绝`→按修正后需求验；`未修复`→验现象是否仍在，实测通过时标注"与清单状态矛盾"）；先输出验收计划等用户确认；
3. **逐条执行**：browser-use 驱动被测站点复现，采集 DOM 快照/截图证据，内置实战经验（SPA click 超时降级、营销弹窗打断、CJK 漏翻扫描排除模型专名、i18n key 裸露识别、登录墙特征）；
4. **出报告**：按 `assets/报告模板.md` 生成 `验收报告.md` + `evidence/` 证据截图。

## 目录结构

```
verify-bug/
├── SKILL.md                    # 触发规则 + 完整执行流程
├── README.md
├── scripts/
│   └── extract_bug_xlsx.py     # Bug 清单 xlsx 解析（含内嵌截图导出）
└── assets/
    └── 报告模板.md              # 验收报告模板
```

## 适用范围

- 主路径：Web 站点（浏览器自动化）。App / 桌面包按同一流程替换驱动手段（adb + uiautomator / Appium / computer-use），报告格式不变。
- 依赖：Modlib Work 的 browser-use 技能；Python 3（标准库）。
