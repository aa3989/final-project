
"""Authenticated calculation BREAD and reporting endpoints."""

import math
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_active_user
from app.database import get_db
from app.models.calculation import Calculation
from app.operations.factory import CalculationFactory
from app.schemas.calculation import (
    CalculationCreate,
    CalculationRead,
)
from app.schemas.report import (
    ReportFilters,
    HistoryFilters,
    ReportStatistics,
    HistoryPage,
)
from app.schemas.user import UserResponse
from app.services.reports import (
    get_report_statistics,
    get_calculation_history,
)


router = APIRouter(
    prefix="/calculations",
    tags=["Calculations"],
)


# ==========================================
# Ownership helper
# ==========================================


def get_owned_calculation(
    calculation_id: int,
    user_id: UUID,
    db: Session,
):
    """Retrieve a calculation belonging to the logged-in user."""

    calculation = (
        db.query(Calculation)
        .filter(
            Calculation.id == calculation_id,
            Calculation.user_id == user_id,
        )
        .first()
    )

    if calculation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Calculation not found",
        )

    return calculation


# ==========================================
# ADD — Create a calculation
# ==========================================


@router.post(
    "",
    response_model=CalculationRead,
    status_code=status.HTTP_201_CREATED,
)
def add_calculation(
    payload: CalculationCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Create and save a calculation for the logged-in user."""

    try:
        result = CalculationFactory.calculate(
            payload.a,
            payload.b,
            payload.type,
        )

        if not math.isfinite(result):
            raise ValueError("Result must be finite")

        calculation = Calculation(
            user_id=current_user.id,
            a=payload.a,
            b=payload.b,
            type=payload.type.value,
            result=result,
        )

        db.add(calculation)
        db.commit()
        db.refresh(calculation)

        return calculation

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


# ==========================================
# BROWSE — Retrieve all owned calculations
# ==========================================


@router.get(
    "",
    response_model=list[CalculationRead],
    status_code=status.HTTP_200_OK,
)
def browse_calculations(
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Retrieve all calculations belonging to the logged-in user."""

    calculations = (
        db.query(Calculation)
        .filter(Calculation.user_id == current_user.id)
        .order_by(Calculation.id.asc())
        .all()
    )

    return calculations


# ==========================================
# REPORTS — Statistics and history
# ==========================================

# Static reporting routes must be registered
# before the dynamic /{calculation_id} route.


@router.get(
    "/stats",
    response_model=ReportStatistics,
    status_code=status.HTTP_200_OK,
    summary="Get calculation statistics",
)
def calculation_statistics(
    filters: Annotated[ReportFilters, Query()],
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Return filtered statistics for the authenticated user."""

    return get_report_statistics(
        db,
        current_user.id,
        filters,
    )


@router.get(
    "/history",
    response_model=HistoryPage,
    status_code=status.HTTP_200_OK,
    summary="Get calculation history",
)
def calculation_history(
    filters: Annotated[HistoryFilters, Query()],
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Return filtered and paginated history for the user."""

    return get_calculation_history(
        db,
        current_user.id,
        filters,
    )


# ==========================================
# READ — Retrieve a specific calculation
# ==========================================


@router.get(
    "/{calculation_id}",
    response_model=CalculationRead,
    status_code=status.HTTP_200_OK,
)
def read_calculation(
    calculation_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Retrieve a specific calculation belonging to the logged-in user."""

    return get_owned_calculation(
        calculation_id,
        current_user.id,
        db,
    )


# ==========================================
# EDIT — Update a calculation
# ==========================================


@router.put(
    "/{calculation_id}",
    response_model=CalculationRead,
    status_code=status.HTTP_200_OK,
)
def update_calculation(
    calculation_id: int,
    payload: CalculationCreate,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Update a calculation belonging to the logged-in user."""

    calculation = get_owned_calculation(
        calculation_id,
        current_user.id,
        db,
    )

    try:
        new_result = CalculationFactory.calculate(
            payload.a,
            payload.b,
            payload.type,
        )

        if not math.isfinite(new_result):
            raise ValueError("Result must be finite")

        calculation.a = payload.a
        calculation.b = payload.b
        calculation.type = payload.type.value
        calculation.result = new_result

        db.commit()
        db.refresh(calculation)

        return calculation

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


# ==========================================
# DELETE — Remove a calculation
# ==========================================


@router.delete(
    "/{calculation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_calculation(
    calculation_id: int,
    db: Session = Depends(get_db),
    current_user: UserResponse = Depends(
        get_current_active_user
    ),
):
    """Delete a calculation belonging to the logged-in user."""

    calculation = get_owned_calculation(
        calculation_id,
        current_user.id,
        db,
    )

    db.delete(calculation)
    db.commit()
