---
name: ai-daily
description: "生成 AI HOT 晨报 HTML 仪表盘。当用户说"AI 日报"、"生成晨报"、"今日 AI 晨报"、"帮我做一份 AI 日报"、"今天 AI 圈有什么，生成一份晨报"时触发。该技能调用 AI HOT 日报接口获取数据，并生成一个橙红渐变风格的单文件 HTML 仪表盘，包含 Hero 统计区、锚点导航、五个版块卡片网格和滚动渐入动画。"
agent_created: true
---

# AI 日报技能

将 AI HOT 每日精选数据生成为单文件 HTML 晨报仪表盘。

## 数据获取

调用 AI HOT 日报接口获取当日数据：

```bash
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
curl -sH "User-Agent: $UA" "https://aihot.virxact.com/api/public/daily"
```

**回退策略：** 若返回数据的 `generatedAt` 对应北京时间早于当日 08:00（即数据尚未生成），则改拉最近一期日报作为当日内容，并在页面顶部 Hero 区注明"数据更新至 [日期]"。

返回的 JSON 结构中：
- `date`: 日报日期
- `generatedAt`: 生成时间戳
- `sections[]`: 五个版块，顺序固定为：模型发布/更新 → 产品发布/更新 → 行业动态 → 论文研究 → 技巧与观点
- 每个 section 含 `label` 和 `items[]`
- 每条 item 含 `title`, `summary`, `sourceUrl`, `sourceName`

## 输出文件

在工作目录下生成 `ai-daily-YYYY-MM-DD.html`。

## 页面结构

### 全局要求

- 纯 HTML/CSS/JS 单文件，所有样式与脚本内联，禁止任何外部资源（无 CDN、无外部字体、无外部图标库）
- 使用系统字体栈：`-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans SC", sans-serif`
- 使用 CSS 变量（在 `:root` 中定义）
- 响应式布局：`card-grid` 使用 `grid-template-columns: repeat(auto-fill, minmax(340px, 1fr))`
- 全局编号贯穿全文（不在每个版块内重新计数），格式为 `#1`, `#2`, ... `#N`
- 所有外部链接使用 `target="_blank" rel="noopener noreferrer"`

### 1. Hero 区

**位置：** 页面顶部，全宽

**样式：** 深色背景（`#0f0a06`），带径向渐变光晕动画

**内容：**
- 顶部 badge：`AI HOT · 晨报`
- 主标题：`AI 行业今日速览`（橙红渐变文字）
- 日期行：`YYYY 年 M 月 D 日 · 星期X`
- 总条数：大号数字（56px，发光效果）
- 五个版块统计条：每个版块一个统计卡片，含彩色圆点、版块名、条数

**彩色圆点颜色：**
- 模型发布/更新：`#ff6b35`
- 产品发布/更新：`#f5a623`
- 行业动态：`#4ecdc4`
- 论文研究：`#a78bfa`
- 技巧与观点：`#34d399`

### 2. 粘性导航栏

**位置：** Hero 下方，`position: sticky; top: 0`

**样式：** 半透明深色背景 + `backdrop-filter: blur(12px)`

**内容：** 五个锚点链接，点击平滑滚动至对应版块；滚动时自动高亮当前所处版块（通过 Intersection Observer 实现）

**链接文字：**
- 🧠 模型
- 🚀 产品
- 🏭 行业
- 📄 论文
- 💡 技巧

### 3. 版块区（共 5 个）

每个版块结构：
- **版块头部：** 左侧彩色竖条（颜色同 Hero 统计圆点）+ 版块标题 + 条数统计
- **卡片网格：** `grid` 布局，每张卡片含：
  - 左上角全局序号 badge（渐变背景，`#ff6b35` → `#ff8c3a`）
  - 标题（15px，粗体）
  - 来源 chip（`sourceName`，小胶囊样式）
  - 时间（人话格式，见下方"时间格式化"）
  - 摘要（≤60 字中文，截取 `summary` 前 60 字 + "…"）
  - "阅读原文" 按钮（箭头图标 + 链接）

### 4. 页脚

两行小字：
- 第一行：`AI HOT 晨报 · YYYY 年 M 月 D 日 · 共 N 条精选资讯`
- 第二行：`数据来源：AI HOT (aihot.virxact.com)`（含链接）

## 时间格式化

将所有时间戳转为北京时间（UTC+8）人话格式：

- 若时间在 **今天 00:00 ~ 23:59** → 显示 `今天上午 HH:MM` / `今天下午 HH:MM`（12小时制）
- 若时间在 **昨天** → 显示 `昨天 HH:MM`
- 若时间在 **2 天前 ~ 7 天前** → 显示 `X 天前`
- 若时间更早 → 显示 `MM 月 DD 日`

**注意：** API 返回的 `generatedAt` 和 item 内无独立时间戳时，统一显示 `今天`。

## 配色方案

```
背景：          #0f0a06（深棕黑）
卡片背景：      #1a100c
卡片悬停：      #241510
主强调色：      #ff6b35（橙红）
渐变结束色：    #ff8c3a
文字主色：      #f0e6dc
文字次要色：    #b8a090
边框色：        #2a1a10
芯片背景：      rgba(255,107,53,0.12)
芯片文字：      #ff8c5a
```

## JavaScript 功能

1. **滚动渐入动画：** 使用 `IntersectionObserver`，所有 `.card` 初始 `opacity:0; transform:translateY(20px)`，进入视口后加 `.visible` 类（过渡 0.3s）
2. **导航高亮：** 使用 `IntersectionObserver` 监听各版块，滚动时更新导航链接的 `.active` 类
3. 不使用任何外部 JS 库，全部原生 JS

## 摘要截取规则

每条 `summary` 字段截取前 **60 个中文字符**（按 Unicode 长度计算，一个中文 = 1，一个英文单词按实际字符数），超出部分加 `…`。若 summary 不足 60 字则完整显示，不加省略号。

## 工作流程

1. 调用 `/api/public/daily` 拉取数据
2. 检查 `generatedAt` 判断是否需要回退
3. 按五个版块顺序遍历 `sections`，全局自增计数器生成序号
4. 将每条资讯映射为卡片 HTML
5. 组装完整 HTML 文档（含 CSS + JS）
6. 写入 `ai-daily-YYYY-MM-DD.html`
7. 调用 `present_files` 展示给用户
