# LoRA 复刻平台 — MVP 设计方案

日期：2026-07-10
状态：设计稿（待用户 review）
开发机：MacBook Pro M4 Pro / 48GB / 20-GPU核 / macOS（Apple Silicon，无 CUDA）

---

## 0. 一句话定位

一个「玩法复刻 + 偏好数据飞轮」平台：用户上传某种 ins 风格的参考图，平台用 VLM 反解出**可调参数化模板**，再用托管的图像编辑模型把用户自己的图复刻成该风格；复刻结果通过**成对盲评 + 用户投票**产生偏好信号，自动沉淀为正/负样本 pair，为后续训练**差分 LoRA** 打底。

**MVP 明确不训练 LoRA。** MVP 只跑通「复刻闭环 + 偏好数据采集」，用托管 API 完成全部模型推理。LoRA 训练是 MVP 验证成功后的下一阶段。

---

## 0.5 为什么 MVP「不训练 LoRA」（两阶段逻辑，务必先理解）

**「训练 LoRA」是什么**：LoRA 是给大模型加装的一小块外挂权重（一个几十 MB 的 `.safetensors` 文件）。要得到它，必须拿一个**已准备好的数据集**在 **GPU** 上跑一轮训练（梯度下降、成百上千步）。这一步慢、贵、需要 CUDA GPU，且前提是**数据集已经存在**。

**MVP「不训练」是什么意思**：MVP 阶段不跑上面那个训练步骤、不产出 `.safetensors`。玩法复刻改由**托管图像编辑模型 + VLM 反解的模板 prompt** 当场完成，即 **in-context editing（免训练复刻）**——全程只是 API 调用，不训练任何权重。

**为什么必须这样**：这是一个「先有鸡还是先有蛋」的问题——

> 训练 LoRA 需要数据集，但项目一开始**根本没有数据集**。而数据集正是从用户「复刻 + 投票 + 二次编辑」中天然产生的正/负样本 pair。

所以顺序必须是：

```
第一阶段 (MVP)：不训练。用免训练复刻先跑通闭环 ──► 攒出 preference pair 数据集
                                                        │
                                                        ▼
第二阶段：数据攒够了，才拿它上云 GPU 训练「差分 LoRA」
```

**结论**：MVP 不是放弃 LoRA，而是「先不训练，先攒够训练它所需的燃料」。这也正好完全避开开发机无 CUDA 的硬伤——攒数据阶段不需要任何本地 GPU。

---

## 1. 关键假设（因用户要求「不中途停」，此处以显式假设替代逐条提问，请在 review 时确认或修正）

- **A1 模型全部走托管 API**：图像编辑走 fal.ai（可选 Replicate）；VLM 反解与评分走 Claude / Gemini。MVP 不自建 GPU。
- **A2 单机开发、单/少用户**：MVP 面向你自己 + 少量内测用户，不做多租户、计费、鉴权体系（仅最简单的本地登录或无登录）。
- **A3 存储走本地文件系统**：图片存本地磁盘（你有 1.3TB），元数据存 SQLite。抽象成接口，后续可换 S3 + Postgres。
- **A4 风格范围**：MVP 先支持「整图风格化复刻」类玩法（ASCII、抠像拼贴、滤镜风等），保留主体细节由编辑模型的 in-context 能力承担。真正的「分图层独立推理」放到 MVP 之后。
- **A5 语言/技术栈**：后端 Python（FastAPI，贴合 ML/VLM 生态）；前端 Next.js + React + Tailwind。

若任一假设不符合你的意图，改这里即可，其余设计据此调整。

---

## 2. MVP 范围（YAGNI）

### In（MVP 必做）
1. 参考图上传 + 玩法（Style）管理。
2. **VLM 反解模板**：参考图 → 结构化模板（风格描述 + 可调参数 JSON）。
3. **复刻生成**：用户输入图 + 模板 → 托管编辑模型 → 复刻结果（一次产多张候选）。
4. **成对盲评**：VLM 对候选做 blind pairwise 比较，产出排序（Bradley-Terry / Elo）。
5. **用户投票 + 数据沉淀**：用户对样本投票，结果落库为正/负样本，自动组装成 preference pair 数据集。
6. **参数微调复刻**：模板暴露的可调参数以 UI 控件呈现，用户可调参后重新生成（这是「分图层编辑」的最小前身）。

### Out（MVP 不做，明确推迟）
- ❌ 真正的 LoRA / 差分 LoRA 训练（下一阶段）。
- ❌ 完整的分图层独立推理（每个图层单独 mask + 单独条件生成）。
- ❌ 多租户 / 计费 / 团队协作 / 权限系统。
- ❌ 自建 GPU 推理集群。
- ❌ 复杂的二次编辑历史树；MVP 只做「单步二次编辑」（对一张结果再下一次编辑指令）。

---

## 3. 核心闭环（数据流）

```
[1] 用户上传参考图 (N 张，同一玩法)
        │
        ▼
[2] VLM 反解  ──►  Template {风格描述, 可调参数[], 需保留的语义[]}
        │            (I2T：图 → 文/参数，不是训练)
        ▼
[3] 用户上传输入图 + 选定 Template(+调参)
        │
        ▼
[4] 编辑模型复刻  ──►  Sample × K (同一输入的多张候选)
        │            (fal: Flux Kontext / Qwen-Image-Edit / Gemini Image)
        ▼
[5] 成对盲评：VLM judge 两两比较 (隐藏来源) ──► 排序/胜负
        │
        ├──►  用户投票 (正/负) ────────────┐
        ▼                                   ▼
[6] 沉淀：PreferencePair (正样本, 负样本, 参考图, 输入图, 模板版本, 参数)
        │
        ▼
    偏好数据集 (ref×N + input×N, 正×N + 负×N)  ──► [下一阶段] 训练差分 LoRA
```

关键点：**每一次复刻、每一次调参重生成、每一次二次编辑，都是一条天然的 pair 数据**（编辑前 vs 编辑后 + 用户偏好方向）。这就是平台对「我们」的核心价值——差分数据自动积累。

---

## 4. 架构与组件

单体 FastAPI 后端 + Next.js 前端 + 异步任务 worker。各组件职责单一、接口清晰：

| 组件 | 职责 | 依赖 | 接口 |
|---|---|---|---|
| `api` (FastAPI) | HTTP 入口、编排各服务 | services | REST |
| `template_parser` | 参考图 → 结构化模板 | VLM client | `parse(refs[]) -> Template` |
| `reproducer` | 输入图+模板 → 候选样本 | ImageEdit client | `reproduce(input, template, k) -> Sample[]` |
| `evaluator` | 候选两两盲评 → 排序 | VLM client | `blind_pairwise(samples[]) -> Ranking` |
| `preference_store` | 投票 → 正/负样本 → pair | DB, storage | `record_vote(...)`, `export_pairs()` |
| `template_optimizer` | 依据高分样本回调优化模板 | VLM client | `refine(template, winners[]) -> Template'` |
| `vlm_client` | 统一封装 Claude/Gemini 调用 | — | `caption()`, `judge()` |
| `imageedit_client` | 统一封装 fal/Replicate 调用 | — | `edit(image, prompt, params)` |
| `storage` | 图片读写抽象 | 本地 FS（可换 S3） | `put/get/url` |
| `jobs` | 异步生成队列 | Redis / 内存队列 | `enqueue`, `status` |
| `web` (Next.js) | 上传、调参、投票、盲评 UI | api | — |

MVP 队列：优先 Redis + RQ；若想再省事，用 FastAPI `BackgroundTasks` + SQLite 状态表起步，后换 RQ。

---

## 5. 数据模型（SQLite → 后续 Postgres）

- **Style**（玩法）：id, name, description, created_at
- **ReferenceImage**：id, style_id, storage_path, meta
- **Template**：id, style_id, version, prompt_text, params_schema(JSON), preserve_spec(JSON), parent_id(可空，用于优化迭代), created_at
- **InputImage**：id, user_ref, storage_path
- **GenerationJob**：id, template_id, input_image_id, params(JSON), status, created_at
- **Sample**：id, job_id, storage_path, template_version, params(JSON), meta
- **Eval**：id, sample_a_id, sample_b_id, winner_id, judge(vlm/user), rationale, created_at
- **Vote**：id, sample_id, user_ref, verdict(pos/neg), created_at
- **PreferencePair**：id, style_id, positive_sample_id, negative_sample_id, reference_ids(JSON), input_image_id, template_version, params(JSON), source(vote/eval/second-edit), created_at

`PreferencePair` 是飞轮产物，导出即训练集。

---

## 6. 五个核心点 → MVP 落地映射

| 用户提出的核心点 | MVP 落地 | 说明 |
|---|---|---|
| 1. 评分改成成对盲评 | ✅ 全量做 | `evaluator.blind_pairwise`，VLM 隐藏来源两两比较，Bradley-Terry 聚合。彻底避免绝对分虚高。 |
| 2. 投票 + 正负样本积累 | ✅ 全量做 | `preference_store`，投票即沉淀 `PreferencePair`。 |
| 3. 二次编辑 | ⚪ 最小版 | 对单张 Sample 再下一次编辑指令 → 新 Sample，且「编辑前→编辑后」自动记为一条 pair。多级历史树推迟。 |
| 4. 模板优化（多选+按评分反优化） | ⚪ 轻量版 | 多选高分样本 → `template_optimizer.refine` 用 VLM 重写模板 prompt/参数默认值，生成 Template 新版本。复杂的参数搜索推迟。 |
| 5. 分图层编辑 + 可调参数 | ⚪ 前身版 | 反解模板即产出**可调参数**并在 UI 暴露为控件，调参可直接重生成。真正的「按图层 mask 独立推理」推迟到 MVP 之后。 |

---

## 7. 模型选型（全托管，2026 现役）

- **VLM（反解 + 盲评）**：Claude Opus 4.8 为主（强推理与结构化输出），Gemini 作为多模态/成本对照。反解输出强制 JSON schema。
- **图像编辑（复刻）**：经 fal.ai 调用，MVP 备选并做 A/B：
  - Flux Kontext（in-context 编辑，保主体强）
  - Qwen-Image-Edit
  - Gemini 2.5 Flash Image（"nano-banana"，指令编辑）
  - 通过 `imageedit_client` 统一封装，便于横评「哪个模型复刻某玩法最好」。
- 选型不锁死：`imageedit_client` 是策略接口，可按玩法路由到不同底模。

---

## 8. 里程碑（建议实现顺序）

1. **M0 骨架**：项目脚手架、`storage`、`vlm_client`、`imageedit_client`（打通一次 fal 编辑 + 一次 VLM 调用）。
2. **M1 反解**：`template_parser` — 参考图 → 结构化模板 JSON，前端能看到并编辑模板。
3. **M2 复刻**：`reproducer` + `jobs` — 输入图 + 模板 → K 张候选，异步生成 + 状态轮询。
4. **M3 盲评**：`evaluator` — VLM 两两盲评 + 排序展示。
5. **M4 飞轮**：`preference_store` + 投票 UI — 投票落库、pair 导出。
6. **M5 迭代**：调参重生成 + 单步二次编辑 + 轻量模板优化。

每个里程碑独立可测、可演示。

---

## 9. 风险与对策

- **R1 编辑模型「保细节」不达预期**：这是复刻质量的命门。对策：`imageedit_client` 多底模可切换 + 盲评量化对比，用数据选模型，而非拍脑袋。
- **R2 VLM 反解模板不稳定/不可复现**：对策：强制 JSON schema 输出 + 固定 few-shot 示例 + 模板版本化，可回滚。
- **R3 API 成本**：一次闭环多次调用 VLM/编辑模型。对策：候选数 K 可配；盲评用便宜档 VLM 初筛、贵档复核；缓存反解结果。
- **R4 概念澄清**：VLM 不「解」出 LoRA，只做 I2T（反解/评分）。真正的差分 LoRA 仍需 GPU 梯度训练，属下一阶段，届时租云 GPU（Runpod/Modal）。MVP 不碰。

---

## 10. 下一阶段（非 MVP，仅备忘）

- 用积累的 `PreferencePair` 训练**差分 LoRA**（云 GPU）。
- 分图层：mask 分割 + 每层独立条件生成 + 每层参数独立可调。
- 多租户、计费、玩法市场。
