"""异步复刻 job 运行器：读 ApplyJob → 跑 Reproducer → 分阶段写回进度。

进度设计（诚实）：图像生成是一次不透明的模型调用，无法得知真实进度，所以按阶段
写：queued(0) → filling(10) → generating(30) → saving(95) → done(100)。
`progress_ticker` 是留给未来做「生成阶段内线性估算爬升」的注入点（例如另起线程
按经验耗时 ~40s 把 progress 从 30 爬到 90），默认是不做事的 no-op，保证测试快速
且确定性——MVP 先保证阶段与终态正确。
"""

import uuid
from typing import Callable

from sqlmodel import Session

from app.db import get_engine
from app.entities import ApplyJob

ProgressTicker = Callable[[ApplyJob, Session], None]


def _noop_ticker(job: ApplyJob, session: Session) -> None:
    return None


class ApplyJobRunner:
    def __init__(
        self,
        session_factory: Callable[[], Session],
        effects,
        assets,
        reproducer,
        progress_ticker: ProgressTicker = _noop_ticker,
    ):
        self._session_factory = session_factory
        self._effects = effects
        self._assets = assets
        self._reproducer = reproducer
        self._progress_ticker = progress_ticker

    def run(self, job_id: str) -> None:
        with self._session_factory() as session:
            job = session.get(ApplyJob, job_id)
            if job is None:
                raise KeyError(job_id)

            try:
                job.status = "running"
                job.stage = "filling"
                job.progress = 10
                session.add(job)
                session.commit()

                recipe = self._effects.get(job.effect_id)
                image = self._assets.get_bytes(job.input_asset_id)

                job.stage = "generating"
                job.progress = 30
                session.add(job)
                session.commit()
                self._progress_ticker(job, session)

                result_bytes = self._reproducer.reproduce(
                    recipe, image, job.overrides, job.preserve, job.instruction
                )

                job.stage = "saving"
                job.progress = 95
                session.add(job)
                session.commit()

                result_asset_id = uuid.uuid4().hex
                self._assets.put(
                    result_bytes, kind="result", content_type="image/png",
                    asset_id=result_asset_id,
                )

                job.status = "done"
                job.stage = "done"
                job.progress = 100
                job.result_asset_id = result_asset_id
                session.add(job)
                session.commit()
            except Exception as exc:
                job.status = "error"
                job.error = str(exc)
                session.add(job)
                session.commit()


def build_and_run(job_id: str, storage, reproducer) -> None:
    """后台任务入口：为 job 单独开 DB 连接，装配 runner 并执行。

    apply 与二次编辑 edit 共用。放在此处避免各 API 端点重复装配逻辑。
    """
    # 延迟导入，避免与 api 层的循环依赖。
    from app.services.assets import AssetService
    from app.services.effects import EffectRepository

    with Session(get_engine()) as session:
        runner = ApplyJobRunner(
            session_factory=lambda: Session(get_engine()),
            effects=EffectRepository(session),
            assets=AssetService(storage, session),
            reproducer=reproducer,
        )
        runner.run(job_id)
