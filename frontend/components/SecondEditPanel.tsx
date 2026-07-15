"use client";

import { useState } from "react";

export function SecondEditPanel({ onEdit }: { onEdit: (instruction: string) => Promise<void> }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const submit = async () => {
    const instruction = text.trim();
    if (!instruction) return;
    setBusy(true);
    setErr(null);
    try {
      await onEdit(instruction);
      setText("");
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="rise card p-6">
      <div className="mono-label mb-4">对话式二次编辑 · refine in words</div>
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          type="text"
          value={text}
          disabled={busy}
          placeholder="用一句话继续微调，如「再强调字符盖住衣服褶皱」"
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
        />
        <button className="btn-safe shrink-0" onClick={submit} disabled={busy || !text.trim()}>
          {busy ? "编辑中…" : "微调 ↺"}
        </button>
      </div>
      <p className="mono-label mt-3 normal-case tracking-normal text-[0.68rem]">
        在上一版结果上继续编辑，每次都会留存为新版本，可评分、可追溯。
      </p>
      {err && <p className="mt-3 font-mono text-sm text-[var(--color-safelight)]">✕ {err}</p>}
    </div>
  );
}
