"use client";

import Image from "next/image";
import { useRef, useState } from "react";
import { parseEffect } from "@/lib/api";
import type { Recipe } from "@/lib/types";

export function ReferenceUploader({ onParsed }: { onParsed: (r: Recipe) => void }) {
  const [files, setFiles] = useState<File[]>([]);
  const [urls, setUrls] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const pick = (list: FileList | null) => {
    if (!list?.length) return;
    const arr = Array.from(list);
    setFiles(arr);
    setUrls(arr.map((f) => URL.createObjectURL(f)));
    setErr(null);
  };

  const develop = async () => {
    if (!files.length) return;
    setBusy(true);
    setErr(null);
    try {
      onParsed(await parseEffect(files));
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rise">
      <div className="flex items-baseline justify-between gap-4">
        <div className="mono-label">01 · 参考图</div>
        <div className="mono-label">Reference set</div>
      </div>

      <button
        type="button"
        onClick={() => inputRef.current?.click()}
        className={`mt-4 w-full card px-6 py-10 text-left transition-colors ${
          files.length ? "" : "hover:border-[var(--color-safelight)]"
        }`}
      >
        <div className="display text-3xl sm:text-4xl text-[var(--color-paper)]">
          放入一组同风格的<span className="italic text-[var(--color-safelight)]"> ins 玩法</span>
        </div>
        <p className="mono-label mt-3 normal-case tracking-normal text-[0.8rem]">
          点此选择多张参考图 · 暗房会看懂它、反解成一份可调效果预设
        </p>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        multiple
        hidden
        onChange={(e) => pick(e.target.files)}
      />

      {urls.length > 0 && (
        <div className="mt-5 flex gap-2 overflow-x-auto pb-2">
          {urls.map((u, i) => (
            <div
              key={i}
              className="relative shrink-0 hairline"
              style={{ width: 96, height: 120, background: "var(--color-ink)" }}
            >
              <Image src={u} alt={`ref ${i + 1}`} fill className="object-cover" unoptimized />
              <span className="absolute bottom-1 left-1 mono-label text-[0.55rem] bg-[var(--color-ink)]/70 px-1">
                {String(i + 1).padStart(2, "0")}
              </span>
            </div>
          ))}
        </div>
      )}

      {err && <p className="mt-4 text-[var(--color-safelight)] text-sm font-mono">✕ {err}</p>}

      <div className="mt-6 flex items-center gap-4">
        <button className="btn-safe" onClick={develop} disabled={!files.length || busy}>
          {busy ? "解析中…" : "解析效果预设 →"}
        </button>
        {files.length > 0 && (
          <span className="mono-label">{files.length} 张已选</span>
        )}
      </div>
    </div>
  );
}
