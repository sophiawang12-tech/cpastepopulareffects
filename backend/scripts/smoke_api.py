"""真机端到端：走真实 /effects/parse + /apply + /jobs + /assets 接口（真实 Gemini）。

不打桩，用真实依赖（真实两段式解析 + 真实图像编辑模型）。

用法（backend/ 下，.env 设好 GEMINI_API_KEY）：
    PYTHONPATH=. uv run python scripts/smoke_api.py <输入图> <输出图> <参考图...>

例：
    PYTHONPATH=. uv run python scripts/smoke_api.py \\
        ../test/input.JPG ../test/output_api.png ../test/IMG_1411.jpg ../test/IMG_1412.JPG
"""

import sys
import time

from fastapi.testclient import TestClient

from app.main import app


def _mime(path: str) -> str:
    p = path.lower()
    if p.endswith(".png"):
        return "image/png"
    return "image/jpeg"


def main(argv: list[str]) -> None:
    if len(argv) < 3:
        print(__doc__)
        raise SystemExit(2)

    input_path, output_path, *ref_paths = argv

    with TestClient(app) as client:  # 触发 startup：初始化 DB
        # 1) 解析：多张参考图 → 存档配方
        print(f"[1/4] POST /effects/parse  ({len(ref_paths)} 张参考图，真实两段式解析)...")
        files = [
            ("references", (p.split("/")[-1], open(p, "rb").read(), _mime(p)))
            for p in ref_paths
        ]
        r = client.post("/effects/parse", files=files)
        r.raise_for_status()
        effect = r.json()
        eid = effect["id"]
        print(f"      → 200  配方: {effect.get('name')} ({effect.get('type')})  id={eid[:8]}")
        print(f"      关键属性: {effect.get('key_attributes')}")
        print(f"      参数: {[p['name'] for p in effect.get('params', [])]}")

        # 2) 复刻：上传输入图，默认参数
        print("[2/4] POST /effects/{id}/apply  (真实图像生成，~40s)...")
        t0 = time.monotonic()
        with open(input_path, "rb") as f:
            r2 = client.post(
                f"/effects/{eid}/apply",
                files=[("input", (input_path.split("/")[-1], f.read(), _mime(input_path)))],
                data={"overrides": "{}"},
            )
        r2.raise_for_status()
        job_id = r2.json()["job_id"]
        print(f"      → 202  job_id={job_id[:8]}")

        # 3) 轮询进度（TestClient 下后台任务已同步跑完，仍演示轮询）
        print("[3/4] GET /jobs/{id}  轮询进度...")
        for _ in range(120):
            j = client.get(f"/jobs/{job_id}").json()
            print(f"      status={j['status']:8} progress={j['progress']:3}  stage={j['stage']}")
            if j["status"] in ("done", "error"):
                break
            time.sleep(1)
        if j["status"] != "done":
            print(f"      任务失败：{j.get('error')}")
            raise SystemExit(1)
        print(f"      完成，用时 {time.monotonic() - t0:.0f}s")

        # 4) 取回结果资产
        print("[4/4] GET /assets/{id}  取回复刻图...")
        a = client.get(f"/assets/{j['result_asset_id']}")
        a.raise_for_status()
        with open(output_path, "wb") as f:
            f.write(a.content)
        print(f"      → {output_path}  ({len(a.content)} bytes)")


if __name__ == "__main__":
    main(sys.argv[1:])
