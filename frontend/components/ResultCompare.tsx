"use client";

import Image from "next/image";
import { assetUrl } from "@/lib/api";

function Frame({ label, tag, src }: { label: string; tag: string; src: string }) {
  return (
    <figure className="min-w-0">
      <div className="flex items-baseline justify-between">
        <figcaption className="mono-label">{label}</figcaption>
        <span className="mono-label">{tag}</span>
      </div>
      <div className="relative mt-2 hairline bg-[var(--color-ink)]" style={{ aspectRatio: "3 / 4" }}>
        <Image src={src} alt={label} fill className="object-contain" unoptimized />
      </div>
    </figure>
  );
}

export function ResultCompare({
  inputUrl,
  resultAssetId,
}: {
  inputUrl: string;
  resultAssetId: string;
}) {
  const result = assetUrl(resultAssetId);
  return (
    <div className="rise">
      <div className="flex items-center gap-3">
        <span className="safelight-dot" />
        <span className="mono-label">复刻完成 · Contact sheet</span>
      </div>
      <div className="mt-5 grid grid-cols-2 gap-4">
        <Frame label="原图" tag="input" src={inputUrl} />
        <Frame label="复刻" tag="output" src={result} />
      </div>
      <div className="mt-6">
        <a className="btn-ghost inline-block" href={result} download="darkroom-result.png" target="_blank" rel="noreferrer">
          下载复刻图 ↓
        </a>
      </div>
    </div>
  );
}
