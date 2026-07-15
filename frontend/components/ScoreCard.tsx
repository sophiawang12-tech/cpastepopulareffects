"use client";

import { useEffect, useRef, useState } from "react";
import { scoreJob } from "@/lib/api";
import type { Score } from "@/lib/types";

function Ring({ value }: { value: number }) {
  const r = 42;
  const c = 2 * Math.PI * r;
  const off = c * (1 - Math.max(0, Math.min(100, value)) / 100);
  return (
    <div className="relative" style={{ width: 108, height: 108 }}>
      <svg width={108} height={108} className="-rotate-90">
        <circle cx={54} cy={54} r={r} fill="none" stroke="var(--color-line)" strokeWidth={6} />
        <circle
          cx={54}
          cy={54}
          r={r}
          fill="none"
          stroke="var(--color-safelight)"
          strokeWidth={6}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={off}
          style={{ transition: "stroke-dashoffset 1s cubic-bezier(0.2,0.7,0.2,1)" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="display text-4xl text-[var(--color-paper)]">{value}</span>
        <span className="mono-label text-[0.5rem]">/ 100</span>
      </div>
    </div>
  );
}

export function ScoreCard({ jobId }: { jobId: string }) {
  const [score, setScore] = useState<Score | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const requestedFor = useRef<string | null>(null);

  useEffect(() => {
    // 每个 jobId 只评分一次（避免 StrictMode 开发期重复触发真实评分调用）。
    if (requestedFor.current === jobId) return;
    requestedFor.current = jobId;
    let alive = true;
    setScore(null);
    setErr(null);
    scoreJob(jobId)
      .then((s) => alive && setScore(s))
      .catch((e) => alive && setErr(e instanceof Error ? e.message : String(e)));
    return () => {
      alive = false;
    };
  }, [jobId]);

  return (
    <div className="rise card p-6">
      <div className="mono-label mb-5">VLM 质量评分 · auto-graded</div>

      {!score && !err && (
        <div className="flex items-center gap-3 font-mono text-sm text-[var(--color-paper-dim)]">
          <span className="safelight-dot" />
          评审中…
        </div>
      )}
      {err && <p className="font-mono text-sm text-[var(--color-safelight)]">✕ {err}</p>}

      {score && (
        <div className="flex flex-col gap-6 sm:flex-row sm:items-start">
          <div className="flex shrink-0 flex-col items-center gap-3">
            <Ring value={score.total} />
          </div>
          <div className="min-w-0 flex-1">
            <div className="space-y-3">
              {score.dimensions.map((d, i) => (
                <div key={i}>
                  <div className="flex items-baseline justify-between">
                    <span className="font-mono text-[0.8rem] text-[var(--color-paper)]">{d.name}</span>
                    <span className="font-mono text-[0.8rem] text-[var(--color-ember)]">{d.score}</span>
                  </div>
                  <div className="mt-1.5 h-1 w-full overflow-hidden bg-[var(--color-ink)]">
                    <div
                      className="h-full"
                      style={{
                        width: `${Math.max(0, Math.min(100, d.score))}%`,
                        background: "linear-gradient(90deg, var(--color-ember), var(--color-safelight))",
                        transition: "width 0.9s cubic-bezier(0.2,0.7,0.2,1)",
                      }}
                    />
                  </div>
                  {d.comment && (
                    <p className="mt-1 font-mono text-[0.68rem] leading-relaxed text-[var(--color-paper-dim)]">
                      {d.comment}
                    </p>
                  )}
                </div>
              ))}
            </div>
            {score.comment && (
              <p className="mt-5 border-l-2 border-[var(--color-safelight)] pl-3 font-mono text-[0.78rem] leading-relaxed text-[var(--color-paper)]/80">
                {score.comment}
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
