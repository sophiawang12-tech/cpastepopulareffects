"use client";

import type { Recipe } from "@/lib/types";

export function RecipeCard({ recipe }: { recipe: Recipe }) {
  return (
    <div className="rise card p-7 sm:p-9">
      <div className="flex items-center gap-3">
        <span className="safelight-dot" />
        <span className="mono-label">效果预设已显影 · Recipe developed</span>
      </div>

      <h2 className="display mt-4 text-5xl sm:text-6xl">
        {recipe.name || "未命名效果预设"}
      </h2>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        {recipe.type && <span className="chip text-[var(--color-ember)]">{recipe.type}</span>}
        <span className="mono-label">id · {recipe.id.slice(0, 8)}</span>
      </div>

      {recipe.description && (
        <p className="mt-5 max-w-2xl text-[0.95rem] leading-relaxed text-[var(--color-paper)]/85">
          {recipe.description}
        </p>
      )}

      {recipe.key_attributes.length > 0 && (
        <div className="mt-6">
          <div className="mono-label">关键属性</div>
          <div className="mt-3 flex flex-wrap gap-2">
            {recipe.key_attributes.map((k, i) => (
              <span key={i} className="chip">
                {k}
              </span>
            ))}
          </div>
        </div>
      )}

      {recipe.prompt_text && (
        <div className="mt-7 hairline bg-[var(--color-ink)] p-4">
          <div className="mono-label mb-2">编辑指令 · edit instruction</div>
          <code className="block whitespace-pre-wrap text-[0.78rem] leading-relaxed text-[var(--color-paper)]/70">
            {recipe.prompt_text}
          </code>
        </div>
      )}
    </div>
  );
}
