# M2-B 前端（Next.js：解析→调参→复刻→进度→对比）Implementation Plan

> **For agentic workers:** 前端为主，含两处小后端增强。UI 用 frontend-design skill 保证质量。验证用 preview_* 工具真跑（同时起后端 + 前端），不靠脑补。

**Goal:** 用 Next.js 建完整可点界面，把功能 1/2/3 串通：上传参考图 → 看配方 → 自动生成参数控件 + 保留项开关 → 上传自己的图 → 一键复刻 + 细粒度进度条 → 结果与原图对比。

**Architecture:** Next.js（App Router, TypeScript, Tailwind）单页主流程，调用后端 REST。后端加 CORS 中间件；并让复刻支持「保留项」运行时生效（feature 2 的「保留原图某属性」）。前端用本地 state 持有参数值，复刻时作为 `overrides` 传给 `/apply`（所见即所调、直接影响生成）。进度条轮询 `GET /jobs/{id}`。

**Tech Stack:** Next.js 15 / React / TypeScript / TailwindCSS；后端沿用 FastAPI。前端在 `frontend/`，后端在 `backend/`。

---

## 后端接口契约（已存在，前端据此对接）
- `POST /effects/parse`（multipart `references[]`）→ `{id, name, type, description, key_attributes[], prompt_text, params[], preserve[]}`
- `GET /effects/{id}` → 同上
- `PATCH /effects/{id}`（`{params?, preserve?}`）→ 更新后的配方
- `POST /effects/{id}/apply`（multipart `input` + form `overrides` JSON [+ 新增 `preserve` JSON]）→ `{job_id}`
- `GET /jobs/{id}` → `{status, progress, stage, result_asset_id, error}`
- `GET /assets/{id}` → 图片字节

参数控件映射：`float/int`→滑杆(带 min/max/step)、`enum`→下拉(options)、`bool`→开关、`str`→文本框。

---

## File Structure
```
backend/app/
  main.py                 # 改：加 CORSMiddleware
  services/reproducer.py  # 改：reproduce 支持 preserve 列表 → 追加到指令
  api/effects.py          # 改：/apply 接收可选 preserve 表单字段
frontend/
  package.json  next.config.ts  tsconfig.json  postcss/tailwind 配置
  .env.local              # NEXT_PUBLIC_API_BASE=http://localhost:8000
  app/ layout.tsx  page.tsx  globals.css
  lib/ types.ts  api.ts  useJobPolling.ts
  components/
    ReferenceUploader.tsx  RecipeCard.tsx  ParamControls.tsx
    PreserveToggles.tsx  ApplyPanel.tsx  ProgressBar.tsx  ResultCompare.tsx
```

---

## Task 1: 后端 CORS（前端能跨域调用）

**Files:** Modify `backend/app/main.py`; Test `backend/tests/test_cors.py`.

- [ ] **Step 1: 测试**：TestClient 发带 `Origin: http://localhost:3000` 的请求，断言响应含 `access-control-allow-origin`。
```python
def test_cors_allows_frontend_origin():
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    r = c.get("/openapi.json", headers={"Origin": "http://localhost:3000"})
    assert r.headers.get("access-control-allow-origin") in ("http://localhost:3000", "*")
```
- [ ] **Step 2: 失败。**
- [ ] **Step 3: 实现**：`main.py` 加
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"],
                   allow_methods=["*"], allow_headers=["*"])
```
- [ ] **Step 4: 绿。 Step 5: 提交** `git commit -m "feat: 后端 CORS 允许前端来源"`。

## Task 2: 后端复刻支持「保留项」运行时生效

**Files:** Modify `backend/app/services/reproducer.py`, `backend/app/api/effects.py`; Test `backend/tests/test_reproducer.py`（补）、`tests/test_api_m2.py`（补）。

- [ ] **Step 1: 测试**（reproducer）：`reproduce(recipe, img, overrides, preserve=["面部"])` 时，传给 editor 的 prompt 末尾包含保留指令与 "面部"。
```python
def test_reproduce_appends_preserve_instruction():
    seen = {}
    editor = ImageEditClient(edit_fn=lambda i,p,pa: (seen.__setitem__("p",p), b"o")[1])
    r = Recipe(style_id="s", version=1, prompt_text="do {a}",
               params=[RecipeParam(name="a",type="enum",default="x",options=["x"],description="")])
    Reproducer(editor).reproduce(r, b"i", {"a":"x"}, preserve=["面部结构"])
    assert "面部结构" in seen["p"] and "preserve" in seen["p"].lower()
```
- [ ] **Step 2: 失败。**
- [ ] **Step 3: 实现**：`reproduce(self, recipe, image, overrides=None, preserve=None)`：填充 prompt 后，若 `preserve` 非空则追加 `"\nPreserve these aspects of the original image: " + ", ".join(preserve) + "."`。`/apply` 端点加可选 `preserve: str = Form("[]")`，解析 JSON 传入；job runner 透传（overrides/preserve 存进 ApplyJob.overrides 里，如 `{"__params__":..., "__preserve__":[...]}`，或给 ApplyJob 加 `preserve` JSON 列。选后者更清晰：`entities.ApplyJob` 加 `preserve: list = Field(default_factory=list, sa_column=Column(JSON))`，`jobs.py` 调 reproduce 时带上）。
- [ ] **Step 4: 补 api 测试**：apply 带 `preserve=["主体"]` 表单，fake editor 记录 prompt 含 "主体"，job done。
- [ ] **Step 5: 全量绿。 Step 6: 提交** `git commit -m "feat: 复刻支持保留项运行时注入"`。

## Task 3: Next.js 脚手架 + Tailwind + API 基址

**Files:** `frontend/` 初始化。

- [ ] **Step 1:** `cd frontend` 处用 `npx create-next-app@latest . --ts --tailwind --app --eslint --no-src-dir --import-alias "@/*"`（非交互加 `--yes`）。
- [ ] **Step 2:** 建 `.env.local`：`NEXT_PUBLIC_API_BASE=http://localhost:8000`。根 `.gitignore` 已忽略 `node_modules`；确认 `frontend/.gitignore` 由脚手架生成。
- [ ] **Step 3:** `npm run build` 通过（空壳）。
- [ ] **Step 4: 提交** `git commit -m "chore: Next.js 前端脚手架"`。

## Task 4: 类型与 API 客户端

**Files:** `frontend/lib/types.ts`, `frontend/lib/api.ts`。

- [ ] **实现** `types.ts`：`RecipeParam`（name/type/default/description/min?/max?/options?）、`Recipe`（id?/name/type/description/key_attributes/prompt_text/params/preserve）、`Job`（status/progress/stage/result_asset_id?/error?）。
- [ ] **实现** `api.ts`（用 `NEXT_PUBLIC_API_BASE`）：`parseEffect(files: File[]): Promise<Recipe>`、`getEffect(id)`、`applyEffect(id, input: File, overrides: Record<string,unknown>, preserve: string[]): Promise<{job_id:string}>`、`getJob(id): Promise<Job>`、`assetUrl(id): string`。均 `fetch`，错误抛出。
- [ ] **提交** `git commit -m "feat: 前端类型与 API 客户端"`。

## Task 5: 参考图上传 + 解析 → 配方卡（功能 1）

**Files:** `components/ReferenceUploader.tsx`, `components/RecipeCard.tsx`, 接进 `app/page.tsx`。

- [ ] `ReferenceUploader`：多选图片、预览缩略图、「解析」按钮 → `parseEffect` → 回调返回 Recipe；解析中显示 loading。
- [ ] `RecipeCard`：展示 `name`（大标题）、`type`（标签）、`description`、`key_attributes`（chips）。
- [ ] `page.tsx`：状态机 step1 上传→解析→显示配方。
- [ ] **验证**（见末尾「联调验证」）：真起前后端，上传参考图看到配方卡。
- [ ] **提交** `git commit -m "feat: 参考图上传与配方展示"`。

## Task 6: 参数控件 + 保留项开关（功能 2）

**Files:** `components/ParamControls.tsx`, `components/PreserveToggles.tsx`。

- [ ] `ParamControls`：按 `param.type` 渲染——`float/int`→`<input type=range>`(min/max，float step=0.05/int step=1)+数值显示；`enum`→`<select>`(options)；`bool`→开关；`str`→`<input type=text>`。受控，值存父级 `overrides` state，`onChange` 即时更新。每个控件显示 `description` 作为标签。
- [ ] `PreserveToggles`：把 `recipe.preserve` 每项渲染成可勾选开关，默认全开；选中集合存父级 `preserve` state。
- [ ] 接进 page，配方卡下方显示控件区，「所见即所调」。
- [ ] **提交** `git commit -m "feat: 参数控件与保留项开关"`。

## Task 7: 一键复刻 + 进度条 + 结果对比（功能 3）

**Files:** `components/ApplyPanel.tsx`, `components/ProgressBar.tsx`, `components/ResultCompare.tsx`, `lib/useJobPolling.ts`。

- [ ] `useJobPolling(jobId)`：`jobId` 变化时每 800ms 轮询 `getJob`，返回 `{status, progress, stage, resultAssetId, error}`，done/error 停止。
- [ ] `ApplyPanel`：上传输入图（预览）、「一键复刻」按钮 → `applyEffect(id, input, overrides, preserve)` → 拿 `job_id` 启动轮询。
- [ ] `ProgressBar`：按 `progress` 显示进度条 + `stage` 文案（queued/filling/generating/saving/done 映射中文：排队/准备指令/生成中/收尾/完成）。生成中平滑过渡。
- [ ] `ResultCompare`：done 后左右对比原输入图与 `assetUrl(result_asset_id)`，带下载按钮。
- [ ] **提交** `git commit -m "feat: 一键复刻、进度条与结果对比"`。

## Task 8: 串联主流程 + 空/错态 + 联调

**Files:** `app/page.tsx`（整合）, `app/globals.css`（微调）。

- [ ] `page.tsx` 完整状态机：上传参考图 → 配方 + 控件 → 上传输入图 → 复刻 → 进度 → 对比；顶部步骤指示。错误 toast/文案；解析/复刻按钮 loading 与禁用态。
- [ ] **提交** `git commit -m "feat: 主流程串联与错误态"`。

---

## 联调验证（真跑，不能省）
用 preview 工具同时起前后端并驱动：
1. 后端：`backend/` 下 `.env` 需含真实 `GEMINI_API_KEY`；后台起 `uv run uvicorn app.main:app --port 8000`。
2. 前端：`preview_start` 起 Next.js dev（3000）。
3. `preview_*` 驱动：上传 `test/IMG_141*.jpg` 参考图 → 见配方「像素拉伸」+ 控件；上传 `test/input.JPG` → 点复刻 → 进度条走完 → 结果对比出现拉伸图。
4. `preview_console_logs` / `preview_network` 确认无报错、接口 200。
5. 截图留证。

## 验收
- 浏览器里能完整点完 1→2→3，参数改动影响生成结果，进度条随 job 前进，最终看到复刻图与原图对比。
- 后端测试仍全绿（Task 1/2 新增测试通过）。

## 后续（本计划之外）
- 功能 4（VLM 评分）、5（对话式二次编辑 + 版本）、6（配方优化闭环）、7（配方对话优化 + 实时翻译）。
