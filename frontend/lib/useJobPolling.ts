"use client";

import { useEffect, useState } from "react";
import { getJob } from "./api";
import type { Job } from "./types";

/** 轮询一个复刻 job 的状态，done/error 时停止。jobId 为 null 时不轮询。 */
export function useJobPolling(jobId: string | null): Job | null {
  const [job, setJob] = useState<Job | null>(null);

  useEffect(() => {
    if (!jobId) {
      setJob(null);
      return;
    }
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;

    const tick = async () => {
      try {
        const j = await getJob(jobId);
        if (!alive) return;
        setJob(j);
        if (j.status === "done" || j.status === "error") return;
      } catch {
        /* 网络抖动：下次再试 */
      }
      if (alive) timer = setTimeout(tick, 800);
    };
    tick();

    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [jobId]);

  return job;
}
