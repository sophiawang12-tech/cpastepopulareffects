"use client";

import { useEffect, useState } from "react";
import { getVersions, rollbackEffect } from "@/lib/api";
import type { EffectVersion, Recipe } from "@/lib/types";

interface Props {
  effectId: string;
  refreshKey: number | string;
  onRolledBack: (r: Recipe) => void;
}

export function VersionList({ effectId, refreshKey, onRolledBack }: Props) {
  const [versions, setVersions] = useState<EffectVersion[]>([]);
  const [busy, setBusy] = useState<number | null>(null);

  useEffect(() => {
    let alive = true;
    getVersions(effectId)
      .then((vs) => alive && setVersions(vs))
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [effectId, refreshKey]);

  if (versions.length <= 1) return null;

  const rollback = async (version: number) => {
    setBusy(version);
    try {
      onRolledBack(await rollbackEffect(effectId, version));
    } catch {
      /* ignore */
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="rise card p-6">
      <div className="mono-label mb-4">效果预设版本 · {versions.length} 版</div>
      <ol className="space-y-2">
        {versions.map((v) => (
          <li
            key={v.version}
            className="flex items-center gap-3 hairline bg-[var(--color-ink)] px-3 py-2"
            style={v.is_current ? { borderColor: "var(--color-safelight)" } : undefined}
          >
            <span className="display text-xl text-[var(--color-safelight)]" style={{ width: 34 }}>
              v{v.version}
            </span>
            <div className="min-w-0 flex-1">
              <div className="font-mono text-[0.8rem] text-[var(--color-paper)] truncate">{v.name || "未命名"}</div>
              <div className="mono-label normal-case tracking-normal text-[0.62rem] truncate">
                {v.prompt_text}
              </div>
            </div>
            {v.is_current ? (
              <span className="chip text-[var(--color-safelight)]">当前</span>
            ) : (
              <button
                className="btn-ghost py-1.5"
                onClick={() => rollback(v.version)}
                disabled={busy !== null}
              >
                {busy === v.version ? "…" : "回滚"}
              </button>
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}
