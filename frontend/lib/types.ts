export type ParamType = "float" | "int" | "enum" | "bool" | "str";

export interface RecipeParam {
  name: string;
  type: ParamType;
  default: unknown;
  description: string;
  min?: number | null;
  max?: number | null;
  options?: string[] | null;
}

export interface Recipe {
  id: string;
  style_id?: string;
  version?: number;
  name: string;
  type: string;
  description: string;
  key_attributes: string[];
  prompt_text: string;
  params: RecipeParam[];
  preserve: string[];
}

export interface ScoreDimension {
  name: string;
  score: number;
  comment: string;
}

export interface Score {
  total: number;
  dimensions: ScoreDimension[];
  comment: string;
}

export interface Version {
  job_id: string;
  instruction: string | null;
  status: string;
  result_asset_id: string | null;
  parent_job_id: string | null;
}

export interface ProposedRecipe {
  name: string;
  type: string;
  description: string;
  key_attributes: string[];
  prompt_text: string;
  params: RecipeParam[];
  preserve: string[];
}

export interface EffectVersion {
  version: number;
  name: string;
  type: string;
  description: string;
  prompt_text: string;
  params: RecipeParam[];
  preserve: string[];
  is_current: boolean;
}

export type JobStatus = "queued" | "running" | "done" | "error";

export interface Job {
  status: JobStatus;
  progress: number;
  stage: string;
  result_asset_id?: string | null;
  error?: string | null;
}
