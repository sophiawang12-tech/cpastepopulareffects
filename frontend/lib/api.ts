import type { EffectVersion, Job, ProposedRecipe, Recipe, Score, Version } from "./types";

const JSON_HEADERS = { "Content-Type": "application/json" };

const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

async function asJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(`${res.status} · ${detail}`);
  }
  return res.json() as Promise<T>;
}

export async function parseEffect(files: File[]): Promise<Recipe> {
  const fd = new FormData();
  files.forEach((f) => fd.append("references", f));
  const res = await fetch(`${BASE}/effects/parse`, { method: "POST", body: fd });
  return asJson<Recipe>(res);
}

export async function getEffect(id: string): Promise<Recipe> {
  return asJson<Recipe>(await fetch(`${BASE}/effects/${id}`));
}

export async function applyEffect(
  id: string,
  input: File,
  overrides: Record<string, unknown>,
  preserve: string[],
): Promise<{ job_id: string }> {
  const fd = new FormData();
  fd.append("input", input);
  fd.append("overrides", JSON.stringify(overrides));
  fd.append("preserve", JSON.stringify(preserve));
  const res = await fetch(`${BASE}/effects/${id}/apply`, { method: "POST", body: fd });
  return asJson<{ job_id: string }>(res);
}

export async function getJob(id: string): Promise<Job> {
  return asJson<Job>(await fetch(`${BASE}/jobs/${id}`));
}

export async function scoreJob(jobId: string): Promise<Score> {
  const res = await fetch(`${BASE}/jobs/${jobId}/score`, { method: "POST" });
  return asJson<Score>(res);
}

export async function editJob(jobId: string, instruction: string): Promise<{ job_id: string }> {
  const fd = new FormData();
  fd.append("instruction", instruction);
  const res = await fetch(`${BASE}/jobs/${jobId}/edit`, { method: "POST", body: fd });
  return asJson<{ job_id: string }>(res);
}

export async function getLineage(jobId: string): Promise<Version[]> {
  const res = await fetch(`${BASE}/jobs/${jobId}/lineage`);
  const body = await asJson<{ versions: Version[] }>(res);
  return body.versions;
}

export async function optimizeEffect(id: string, goal: string): Promise<ProposedRecipe> {
  const res = await fetch(`${BASE}/effects/${id}/optimize`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ goal }),
  });
  return asJson<ProposedRecipe>(res);
}

export async function adoptEffect(id: string, proposed: ProposedRecipe): Promise<Recipe> {
  const res = await fetch(`${BASE}/effects/${id}/adopt`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify(proposed),
  });
  return asJson<Recipe>(res);
}

export async function getVersions(id: string): Promise<EffectVersion[]> {
  const body = await asJson<{ versions: EffectVersion[] }>(
    await fetch(`${BASE}/effects/${id}/versions`),
  );
  return body.versions;
}

export async function rollbackEffect(id: string, version: number): Promise<Recipe> {
  const res = await fetch(`${BASE}/effects/${id}/rollback`, {
    method: "POST",
    headers: JSON_HEADERS,
    body: JSON.stringify({ version }),
  });
  return asJson<Recipe>(res);
}

export function assetUrl(id: string): string {
  return `${BASE}/assets/${id}`;
}
