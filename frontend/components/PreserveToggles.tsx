"use client";

interface Props {
  preserve: string[];
  enabled: Set<string>;
  onToggle: (item: string) => void;
}

export function PreserveToggles({ preserve, enabled, onToggle }: Props) {
  if (!preserve.length) {
    return <p className="mono-label">此效果预设未标注需保留的属性</p>;
  }
  return (
    <div className="flex flex-wrap gap-2">
      {preserve.map((item) => {
        const on = enabled.has(item);
        return (
          <button
            key={item}
            type="button"
            onClick={() => onToggle(item)}
            className="font-mono text-[0.74rem] rounded-full px-3 py-1.5 transition-all"
            style={{
              border: `1px solid ${on ? "var(--color-safelight)" : "var(--color-line)"}`,
              color: on ? "var(--color-safelight)" : "var(--color-paper-dim)",
              background: on ? "rgba(255,67,38,0.08)" : "transparent",
            }}
          >
            {on ? "◉ " : "○ "}
            {item}
          </button>
        );
      })}
    </div>
  );
}
