"use client";

import type { Job } from "@/lib/types";

const STAGE_LABEL: Record<string, string> = {
  queued: "排队中",
  filling: "准备指令",
  generating: "显影中",
  saving: "定影收尾",
  done: "完成",
  error: "出错",
};

export function ProgressBar({ job }: { job: Job }) {
  const running = job.status === "running" || job.status === "queued";
  const pct = Math.max(0, Math.min(100, job.progress));
  const label = STAGE_LABEL[job.stage] ?? job.stage;

  return (
    <div className="rise">
      <div className="flex items-baseline justify-between">
        <span className="font-mono text-[0.82rem] text-[var(--color-paper)]">
          {job.status === "error" ? "显影失败" : label}
          {running && <span className="ml-1 text-[var(--color-safelight)]">…</span>}
        </span>
        <span className="font-mono text-[0.82rem] text-[var(--color-safelight)]">{pct}%</span>
      </div>

      <div className="mt-3 h-2 w-full overflow-hidden hairline bg-[var(--color-ink)]">
        <div
          className={`h-full ${running ? "developing" : ""}`}
          style={{
            width: `${pct}%`,
            background:
              job.status === "error"
                ? "var(--color-line)"
                : "linear-gradient(90deg, var(--color-ember), var(--color-safelight))",
            transition: "width 0.6s cubic-bezier(0.2,0.7,0.2,1)",
          }}
        />
      </div>

      {job.status === "error" && (
        <p className="mt-3 font-mono text-sm text-[var(--color-safelight)]">✕ {job.error}</p>
      )}
    </div>
  );
}
