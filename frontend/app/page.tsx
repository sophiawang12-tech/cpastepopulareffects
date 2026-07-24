"use client";

import { useState } from "react";
import { ApplyPanel } from "@/components/ApplyPanel";
import { OptimizePanel } from "@/components/OptimizePanel";
import { ParamControls } from "@/components/ParamControls";
import { PreserveToggles } from "@/components/PreserveToggles";
import { VersionList } from "@/components/VersionList";
import { ProgressBar } from "@/components/ProgressBar";
import { RecipeCard } from "@/components/RecipeCard";
import { ReferenceUploader } from "@/components/ReferenceUploader";
import { ResultCompare } from "@/components/ResultCompare";
import { ScoreCard } from "@/components/ScoreCard";
import { SecondEditPanel } from "@/components/SecondEditPanel";
import { VersionTimeline } from "@/components/VersionTimeline";
import { assetUrl, editJob } from "@/lib/api";
import { useJobPolling } from "@/lib/useJobPolling";
import type { Recipe } from "@/lib/types";

function SectionHead({ index, title, en }: { index: string; title: string; en: string }) {
  return (
    <div className="mb-6 flex items-end gap-4 border-b border-[var(--color-line)] pb-3">
      <span className="display text-4xl text-[var(--color-safelight)]">{index}</span>
      <div className="flex-1">
        <div className="font-mono text-[0.95rem] text-[var(--color-paper)]">{title}</div>
        <div className="mono-label">{en}</div>
      </div>
    </div>
  );
}

export default function Home() {
  const [recipe, setRecipe] = useState<Recipe | null>(null);
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [preserveOn, setPreserveOn] = useState<Set<string>>(new Set());
  const [jobId, setJobId] = useState<string | null>(null);
  const [inputUrl, setInputUrl] = useState<string | null>(null);
  const [rootInputUrl, setRootInputUrl] = useState<string | null>(null);

  const job = useJobPolling(jobId);

  const onParsed = (r: Recipe) => {
    const v: Record<string, unknown> = {};
    r.params.forEach((p) => (v[p.name] = p.default));
    setValues(v);
    setPreserveOn(new Set(r.preserve));
    setJobId(null);
    setInputUrl(null);
    setRootInputUrl(null);
    setRecipe(r);
  };

  // 二次编辑：以当前结果为输入，按指令生成新版本
  const startEdit = async (instruction: string) => {
    if (!jobId || !job?.result_asset_id) return;
    const before = assetUrl(job.result_asset_id);
    const { job_id } = await editJob(jobId, instruction);
    setInputUrl(before);
    setJobId(job_id);
  };

  // 时间线上点选历史版本查看
  const pickVersion = (pickedJobId: string, beforeUrl: string | null) => {
    setInputUrl(beforeUrl ?? rootInputUrl);
    setJobId(pickedJobId);
  };

  // 采纳改进效果预设 / 回滚版本后，换用新效果预设并重置控件（保留已有结果）
  const swapRecipe = (r: Recipe) => {
    const v: Record<string, unknown> = {};
    r.params.forEach((p) => (v[p.name] = p.default));
    setValues(v);
    setPreserveOn(new Set(r.preserve));
    setRecipe(r);
  };

  const togglePreserve = (item: string) =>
    setPreserveOn((prev) => {
      const next = new Set(prev);
      if (next.has(item)) next.delete(item);
      else next.add(item);
      return next;
    });

  const done = job?.status === "done" && job.result_asset_id && inputUrl;

  return (
    <div className="mx-auto max-w-5xl px-5 sm:px-8">
      <header className="flex items-center justify-between py-6">
        <div className="flex items-center gap-3">
          <span className="safelight-dot" />
          <span className="font-mono text-sm tracking-[0.3em]">DARKROOM</span>
        </div>
        <span className="mono-label hidden sm:block">image → recipe → print</span>
      </header>

      <section className="pt-8 pb-14">
        <div className="mono-label">效果复刻暗房 · auto-recipe lab</div>
        <h1 className="display mt-4 text-6xl sm:text-8xl">
          把任何<span className="italic text-[var(--color-safelight)]">玩法</span>，
          <br />
          冲洗成你的。
        </h1>
        <p className="mt-6 max-w-xl font-mono text-[0.86rem] leading-relaxed text-[var(--color-paper)]/70">
          丢进一组你想复刻的 ins 参考图 → 暗房反解成一份带可调旋钮的效果预设 →
          套到你自己的照片上，一键显影。
        </p>
      </section>

      <section className="pb-16">
        <SectionHead index="01" title="上传参考图，反解效果预设" en="Reference → Recipe" />
        <ReferenceUploader onParsed={onParsed} />
      </section>

      {recipe && (
        <section className="pb-16">
          <SectionHead index="02" title="看效果预设 · 调旋钮" en="Recipe & knobs" />
          <RecipeCard recipe={recipe} />

          <div className="mt-6 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
            <div className="card p-6">
              <div className="mono-label mb-5">可调参数 · 所见即所调</div>
              <ParamControls
                params={recipe.params}
                values={values}
                onChange={(name, v) => setValues((prev) => ({ ...prev, [name]: v }))}
              />
            </div>
            <div className="card p-6">
              <div className="mono-label mb-5">保留原图属性</div>
              <PreserveToggles preserve={recipe.preserve} enabled={preserveOn} onToggle={togglePreserve} />
            </div>
          </div>

          <div className="mt-6 space-y-6">
            <OptimizePanel recipe={recipe} onAdopted={swapRecipe} />
            <VersionList
              effectId={recipe.id}
              refreshKey={recipe.version ?? 0}
              onRolledBack={swapRecipe}
            />
          </div>
        </section>
      )}

      {recipe && (
        <section className="pb-24">
          <SectionHead index="03" title="上传你的图 · 一键复刻" en="Print your photo" />
          <ApplyPanel
            recipeId={recipe.id}
            overrides={values}
            preserve={Array.from(preserveOn)}
            onJob={(id, url) => {
              setInputUrl(url);
              setRootInputUrl(url);
              setJobId(id);
            }}
          />

          {job && !done && (
            <div className="mt-8 card p-6">
              <ProgressBar job={job} />
            </div>
          )}

          {done && (
            <div className="mt-8 space-y-6">
              <ResultCompare inputUrl={inputUrl!} resultAssetId={job!.result_asset_id!} />
              <ScoreCard jobId={jobId!} />
              <SecondEditPanel onEdit={startEdit} />
              <VersionTimeline
                jobId={jobId!}
                activeJobId={jobId!}
                refreshKey={job!.result_asset_id!}
                rootInputUrl={rootInputUrl}
                onPick={pickVersion}
              />
            </div>
          )}
        </section>
      )}

      <footer className="border-t border-[var(--color-line)] py-8 mono-label">
        DARKROOM · v0.2 · gemini-3.5-flash × gemini-3-pro-image
      </footer>
    </div>
  );
}
