"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { assetUrl, getLineage } from "@/lib/api";
import type { Version } from "@/lib/types";

interface Props {
  jobId: string;
  refreshKey: string; // 变化时重取谱系（如当前 job 状态变为 done）
  onPick: (jobId: string, beforeUrl: string | null) => void;
  activeJobId: string;
  rootInputUrl: string | null;
}

export function VersionTimeline({ jobId, refreshKey, onPick, activeJobId, rootInputUrl }: Props) {
  const [versions, setVersions] = useState<Version[]>([]);

  useEffect(() => {
    let alive = true;
    getLineage(jobId)
      .then((vs) => alive && setVersions(vs))
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [jobId, refreshKey]);

  if (versions.length <= 1) return null;

  return (
    <div className="rise card p-6">
      <div className="mono-label mb-4">版本时间线 · {versions.length} 版</div>
      <div className="flex gap-3 overflow-x-auto pb-2">
        {versions.map((v, i) => {
          const active = v.job_id === activeJobId;
          const prev = versions[i - 1];
          const beforeUrl = i === 0 ? rootInputUrl : prev?.result_asset_id ? assetUrl(prev.result_asset_id) : null;
          return (
            <button
              key={v.job_id}
              type="button"
              onClick={() => v.result_asset_id && onPick(v.job_id, beforeUrl)}
              className="group shrink-0 text-left"
              style={{ width: 132 }}
            >
              <div
                className="relative hairline"
                style={{
                  aspectRatio: "3 / 4",
                  background: "var(--color-ink)",
                  outline: active ? "2px solid var(--color-safelight)" : "none",
                  outlineOffset: 2,
                }}
              >
                {v.result_asset_id ? (
                  <Image src={assetUrl(v.result_asset_id)} alt={`v${i}`} fill className="object-cover" unoptimized />
                ) : (
                  <div className="flex h-full items-center justify-center mono-label">
                    {v.status === "error" ? "失败" : "生成中"}
                  </div>
                )}
                <span className="absolute left-1 top-1 mono-label bg-[var(--color-ink)]/80 px-1 text-[0.55rem]">
                  {i === 0 ? "原始" : `v${i}`}
                </span>
              </div>
              <p className="mt-1.5 line-clamp-2 font-mono text-[0.66rem] leading-snug text-[var(--color-paper-dim)]">
                {v.instruction ?? "首次复刻"}
              </p>
            </button>
          );
        })}
      </div>
    </div>
  );
}
