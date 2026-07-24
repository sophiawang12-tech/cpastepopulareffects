"use client";

import { useState } from "react";
import { adoptEffect, optimizeEffect } from "@/lib/api";
import type { ProposedRecipe, Recipe } from "@/lib/types";

function PromptBlock({ label, text, accent }: { label: string; text: string; accent?: boolean }) {
  return (
    <div className="min-w-0 flex-1">
      <div className="mono-label mb-1.5" style={accent ? { color: "var(--color-safelight)" } : undefined}>
        {label}
      </div>
      <div className="hairline bg-[var(--color-ink)] p-3">
        <code className="block whitespace-pre-wrap text-[0.72rem] leading-relaxed text-[var(--color-paper)]/75">
          {text || "—"}
        </code>
      </div>
    </div>
  );
}

export function OptimizePanel({ recipe, onAdopted }: { recipe: Recipe; onAdopted: (r: Recipe) => void }) {
  const [goal, setGoal] = useState("");
  const [proposed, setProposed] = useState<ProposedRecipe | null>(null);
  const [busy, setBusy] = useState<"opt" | "adopt" | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const propose = async () => {
    setBusy("opt");
    setErr(null);
    try {
      setProposed(await optimizeEffect(recipe.id, goal));
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  };

  const adopt = async () => {
    if (!proposed) return;
    setBusy("adopt");
    setErr(null);
    try {
      const r = await adoptEffect(recipe.id, proposed);
      setProposed(null);
      setGoal("");
      onAdopted(r);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="rise card p-6">
      <div className="mono-label mb-4">效果预设优化闭环 · optimize recipe</div>
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          type="text"
          value={goal}
          disabled={busy !== null}
          placeholder="想让效果预设往哪改？如「拉伸再夸张、主体更清晰」（留空=按评分做通用优化）"
          onChange={(e) => setGoal(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && propose()}
        />
        <button className="btn-ghost shrink-0" onClick={propose} disabled={busy !== null}>
          {busy === "opt" ? "生成中…" : "生成改进提议 ⚗"}
        </button>
      </div>

      {err && <p className="mt-3 font-mono text-sm text-[var(--color-safelight)]">✕ {err}</p>}

      {proposed && (
        <div className="mt-6 rise">
          <div className="mono-label mb-3">
            提议：{proposed.name}
            {proposed.name !== recipe.name && (
              <span className="text-[var(--color-paper-dim)]">（原「{recipe.name}」）</span>
            )}
          </div>
          <div className="flex flex-col gap-4 sm:flex-row">
            <PromptBlock label="当前编辑指令" text={recipe.prompt_text} />
            <PromptBlock label="提议编辑指令" text={proposed.prompt_text} accent />
          </div>
          <p className="mono-label mt-3 normal-case tracking-normal text-[0.66rem]">
            参数：{recipe.params.map((p) => p.name).join(" / ") || "—"} → {proposed.params.map((p) => p.name).join(" / ") || "—"}
          </p>
          <div className="mt-4 flex items-center gap-3">
            <button className="btn-safe" onClick={adopt} disabled={busy !== null}>
              {busy === "adopt" ? "采纳中…" : "采纳为新版本 ✓"}
            </button>
            <button className="btn-ghost" onClick={() => setProposed(null)} disabled={busy !== null}>
              放弃
            </button>
          </div>
          <p className="mono-label mt-3 normal-case tracking-normal text-[0.64rem]">
            采纳后效果预设即更新为新版本，可在下方「一键复刻」用留出图重生成对比；不满意随时回滚。
          </p>
        </div>
      )}
    </div>
  );
}
