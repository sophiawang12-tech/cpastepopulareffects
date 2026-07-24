"use client";

import type { RecipeParam } from "@/lib/types";

interface Props {
  params: RecipeParam[];
  values: Record<string, unknown>;
  onChange: (name: string, value: unknown) => void;
}

function Row({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-4">
        <span className="font-mono text-[0.82rem] text-[var(--color-paper)]">{label}</span>
        {hint !== undefined && (
          <span className="font-mono text-[0.8rem] text-[var(--color-safelight)]">{hint}</span>
        )}
      </div>
      <div className="mt-2.5">{children}</div>
    </div>
  );
}

function Control({
  p,
  value,
  onChange,
}: {
  p: RecipeParam;
  value: unknown;
  onChange: (v: unknown) => void;
}) {
  const desc = p.description || p.name;

  if (p.type === "float" || p.type === "int") {
    const min = p.min ?? 0;
    const max = p.max ?? (p.type === "int" ? 10 : 1);
    const step = p.type === "int" ? 1 : 0.05;
    const v = Number(value ?? p.default ?? min);
    return (
      <Row label={desc} hint={p.type === "int" ? String(v) : v.toFixed(2)}>
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={v}
          onChange={(e) => onChange(p.type === "int" ? parseInt(e.target.value) : parseFloat(e.target.value))}
        />
        <div className="mt-1 flex justify-between mono-label text-[0.55rem]">
          <span>{min}</span>
          <span className="lowercase tracking-normal opacity-60">{p.name}</span>
          <span>{max}</span>
        </div>
      </Row>
    );
  }

  if (p.type === "enum") {
    const v = String(value ?? p.default ?? "");
    return (
      <Row label={desc}>
        <select value={v} onChange={(e) => onChange(e.target.value)} className="w-full">
          {(p.options ?? []).map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>
      </Row>
    );
  }

  if (p.type === "bool") {
    const on = Boolean(value ?? p.default);
    return (
      <Row label={desc} hint={on ? "ON" : "OFF"}>
        <button
          type="button"
          onClick={() => onChange(!on)}
          className="hairline flex h-6 w-12 items-center rounded-full px-0.5 transition-colors"
          style={{ background: on ? "var(--color-safelight)" : "var(--color-surface-2)" }}
        >
          <span
            className="h-4 w-4 rounded-full bg-[var(--color-canvas)] transition-transform"
            style={{ transform: on ? "translateX(24px)" : "translateX(0)" }}
          />
        </button>
      </Row>
    );
  }

  // str
  const v = String(value ?? p.default ?? "");
  return (
    <Row label={desc}>
      <input type="text" value={v} onChange={(e) => onChange(e.target.value)} />
    </Row>
  );
}

export function ParamControls({ params, values, onChange }: Props) {
  if (!params.length) {
    return <p className="mono-label">此效果预设没有可调参数</p>;
  }
  return (
    <div className="space-y-6">
      {params.map((p) => (
        <Control key={p.name} p={p} value={values[p.name]} onChange={(v) => onChange(p.name, v)} />
      ))}
    </div>
  );
}
