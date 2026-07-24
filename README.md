# DARKROOM · AI 图像玩法复刻与偏好数据平台

> 丢进一组你想复刻的 ins 风格参考图 → 平台自动**反解成一份可调参数化「效果预设」** → 套到你自己的照片上一键复刻 → VLM 自动评分 → 自然语言二次微调。

## 这个产品解决什么

**痛点**：社交平台上的爆款图像玩法（字符风、抠像拼贴、大头贴、游戏世界融合……）层出不穷，但普通用户想复刻时——找不到同款模板，手写 AI 编辑 prompt 门槛又高、反复试也调不出理想效果，而且「越改越差」还无从量化。

**怎么解决**：用户只需上传几张想复刻的参考图，平台用视觉大模型自动「看懂」并**反解成一份带可调旋钮的效果预设**，一键套到自己的照片上；生成后由模型**自动多维评分**，可用一句话继续微调、留存版本、并按评分**自动优化效果预设**——把「找模板 → 写 prompt → 反复试」压缩成「上传 → 调滑杆 → 复刻」。

**价值**：
- **对用户**：零 prompt 门槛快速复刻想要的玩法，所见即所调、有据可依（自动评分），不满意可一键回滚。
- **对平台**：用户在「复刻 + 二次编辑」中产生的天然编辑偏好，被自动沉淀为**差分数据**，为训练更懂用户审美的模型积累燃料。

---

## 玩法示例

平台要复刻的，正是这类在社交平台上流行的图像玩法——用户只需丢进几张同风格参考图，平台即自动反解成效果预设、套到自己的照片上：

<table>
<tr>
<td align="center" width="33%"><img src="docs/media/01-collage.JPG" width="240"><br><sub><b>抠像手写拼贴</b> · <i>evening walks</i></sub></td>
<td align="center" width="33%"><img src="docs/media/03-bobblehead.jpg" width="240"><br><sub><b>大头贴</b> · 夸张头身比</sub></td>
<td align="center" width="33%"><img src="docs/media/02-minecraft.jpg" width="240"><br><sub><b>游戏世界融合</b> · Minecraft</sub></td>
</tr>
</table>

<sub>示例图为对应 Instagram 创作者作品，仅作玩法风格示意，版权归原作者所有 · credits: ig&nbsp;@safpovs / ahad&nbsp;rufaidah / muse&nbsp;rithika 等</sub>

---

## 功能一览

| # | 功能 | 说明 | 状态 |
|---|------|------|------|
| 1 | 效果解析 | 上传参考图 → 两段式反解为效果预设（名称/类型/描述/关键属性/编辑指令/可调参数），无需手写 prompt | ✅ |
| 2 | 参数化调节 | 效果预设自带滑杆/下拉/开关，所见即所调，并可勾选「保留原图某属性」 | ✅ |
| 3 | 一键复刻 + 进度 | 上传自己的图一键套用，异步任务带分阶段进度条 | ✅ |
| 4 | VLM 质量评分 | 生成后由视觉模型自动打分：总分 + 多维明细 + 中文点评 | ✅ |
| 5 | 对话式二次编辑 | 对结果用自然语言多轮微调，每次留版本、可评分、可追溯 | ✅ |
| 6 | 效果预设优化闭环 | 依据累计评分 + 诉求自动提议改进效果预设 → 采纳/放弃 → 版本快照 + 一键回滚 | ✅ |
| 7 | 效果预设对话优化 + 实时翻译 | 与 AI 对话直接改效果预设；英文编辑指令旁实时中文对照、差异高亮 | 🚧 规划中 |

---

## 架构与设计取舍

- **两段式反解**（借鉴并改进）：便宜的视觉模型（`gemini-3.5-flash`）先「看图理解」→ 强 LLM 蒸馏成结构化效果预设，感知与结构化分离，质量更高、成本更低；蒸馏器可插拔（未来可换 Claude）。
- **可注入 transport**：所有外部模型调用（VLM / 图像编辑）都封装在可注入的 transport 函数后面——因此**全部业务逻辑可离线、无 API key 单测**（78 项测试全绿）。
- **占位符契约**：效果预设参数强制 ASCII `snake_case` + `{name}` 占位符，保证「所见即所调」的参数真正影响生成，并对不规范占位符容错、不崩任务。
- **异步复刻 job**：图像生成是一次 ~20-40s 的不透明调用，用分阶段估算进度（排队→准备指令→显影中→定影→完成）+ 前端轮询。
- **版本化**：效果预设版本用不可变快照 + 当前指针；二次编辑用 job 版本链（`parent_job_id`），均可追溯/回滚。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12 · FastAPI · SQLModel(SQLite) · pytest |
| 前端 | Next.js · React · TypeScript · Tailwind CSS |
| 模型（托管） | 视觉/文本：`gemini-3.5-flash`　图像编辑：`gemini-3-pro-image-preview` |

---

## 快速开始

### 1. 后端

```bash
cd backend
cp .env.example .env      # 填入你的 GEMINI_API_KEY（AI Studio 获取）
uv venv --python 3.12 && uv sync --dev
uv run uvicorn app.main:app --port 8000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev               # http://localhost:3000
```

打开 http://localhost:3000，上传一组参考图即可跑通「解析 → 调参 → 复刻 → 评分 → 二次编辑 → 效果预设优化」全流程。

### 3. 测试

```bash
cd backend && uv run pytest -q     # 78 passed，全部离线、无需 API key
```

---

## 项目结构

```
backend/
  app/
    clients/      # 可注入 transport：VLM / 图像编辑 / Gemini 接线
    services/     # 反解 / 复刻 / 评分 / 优化 / 异步 job / 资产 / 效果预设仓储
    api/          # effects / jobs / assets 路由
    entities.py   # SQLModel：Effect / EffectVersion / ApplyJob / Score / Asset
  tests/          # 78 项离线单测
  scripts/        # 真机端到端冒烟脚本
frontend/
  app/            # Next.js 页面 + DARKROOM 主题
  components/     # 上传/效果预设卡/参数控件/进度/结果对比/评分/二次编辑/版本
  lib/            # 类型 · API 客户端 · 轮询 hook
docs/superpowers/ # 设计方案与分阶段实现计划
```

## Roadmap

- [ ] 功能 7：效果预设对话优化 + 编辑指令实时中英对照与差异高亮
- [ ] 成对盲评（Bradley-Terry）替代绝对打分，进一步抗评分虚高
- [ ] 差分 LoRA 训练执行器（云 GPU），闭合数据飞轮
- [ ] 分图层独立推理
