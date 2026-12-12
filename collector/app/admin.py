"""POST /collect/run и GET /collect/runs/{run_id} (ФТ-1.4, НФТ-3).

Доступ с заголовком X-Admin-Key (НФТ-1): зависимость require_admin_key
из app.security — fail-closed (пустой ADMIN_KEY — 404, неверный ключ —
403, сравнение constant-time), та же защита, что у всех служебных
маршрутов collector.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from app.runner import RunInfo, RunInProgressError
from app.security import require_admin_key

router = APIRouter(tags=["collect"], dependencies=[Depends(require_admin_key)])


class RunAccepted(BaseModel):
    run_id: str


@router.post("/collect/run", status_code=status.HTTP_202_ACCEPTED)
async def start_collect_run(request: Request) -> RunAccepted:
    """Ставит сбор в фон и возвращает run_id; активный запуск — 409."""
    runner = request.app.state.runner
    try:
        run_id = await runner.start_cycle("manual")
    except RunInProgressError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from None
    return RunAccepted(run_id=run_id)


@router.get("/collect/runs/{run_id}")
async def collect_run_status(run_id: str, request: Request) -> RunInfo:
    info = request.app.state.runner.run_info(run_id)
    if info is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Запуск не найден"
        )
    return info
