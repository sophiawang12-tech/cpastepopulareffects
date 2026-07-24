"use client";

import Image from "next/image";
import { useRef, useState } from "react";
import { applyEffect } from "@/lib/api";

interface Props {
  recipeId: string;
  overrides: Record<string, unknown>;
  preserve: string[];
  onJob: (jobId: string, inputUrl: string) => void;
}

export function ApplyPanel({ recipeId, overrides, preserve, onJob }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const pick = (list: FileList | null) => {
    const f = list?.[0];
    if (!f) return;
    setFile(f);
    setUrl(URL.createObjectURL(f));
    setErr(null);
  };

  const print = async () => {
    if (!file || !url) return;
    setBusy(true);
    setErr(null);
    try {
      const { job_id } = await applyEffect(recipeId, file, overrides, preserve);
      onJob(job_id, url);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rise">
      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        className="relative w-full card overflow-hidden transition-colors hover:border-[var(--color-safelight)]"
        style={{ minHeight: 220 }}
      >
        {url ? (
          <Image src={url} alt="input" fill className="object-cover opacity-90" unoptimized />
        ) : (
          <div className="px-6 py-14 text-left">
            <div className="display text-3xl text-[var(--color-paper)]">放入你自己的照片</div>
            <p className="mono-label mt-3 normal-case tracking-normal text-[0.8rem]">
              点此选择一张图 · 暗房会把效果预设套上去
            </p>
          </div>
        )}
      </button>
      <input ref={inputRef} type="file" accept="image/*" hidden onChange={(e) => pick(e.target.files)} />

      {err && <p className="mt-4 font-mono text-sm text-[var(--color-safelight)]">✕ {err}</p>}

      <div className="mt-6 flex items-center gap-4">
        <button className="btn-safe" onClick={print} disabled={!file || busy}>
          {busy ? "送印中…" : "一键复刻 ◉"}
        </button>
        {preserve.length > 0 && (
          <span className="mono-label normal-case tracking-normal">
            保留 {preserve.length} 项属性
          </span>
        )}
      </div>
    </div>
  );
}
