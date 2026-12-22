from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.expense import Expense
from app.schemas.expense import ExpenseCreate, ExpenseResponse
from fastapi import APIRouter, Depends, HTTPException
from app.schemas.expense import ExpenseCreate, ExpenseResponse, ExpenseUpdate
from app.models.expense_split import ExpenseSplit
from app.schemas.expense_split import ExpenseSplitRequest, ExpenseSplitResponse
from app.models.settlement import Settlement
from app.schemas.settlement import SettlementCreate, SettlementResponse

from app.core.security import get_current_user

router = APIRouter(
    prefix="/expenses",
    tags=["Expenses"],
    dependencies=[Depends(get_current_user)]
)


@router.post("/", response_model=ExpenseResponse)
def create_expense(
    expense: ExpenseCreate,
    db: Session = Depends(get_db)
):
    new_expense = Expense(
        group_id=expense.group_id,
        paid_by=expense.paid_by,
        title=expense.title,
        amount=expense.amount,
        description=expense.description
    )

    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)

    return new_expense

@router.get("/groups/{group_id}", response_model=list[ExpenseResponse])
def get_group_expenses(
    group_id: int,
    db: Session = Depends(get_db)
):
    expenses = db.query(Expense).filter(
        Expense.group_id == group_id
    ).all()

    return expenses

@router.get("/{expense_id}", response_model=ExpenseResponse)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if expense is None:
      raise HTTPException(
        status_code=404,
        detail="Expense not found"
    )
    return expense

@router.put("/{expense_id}", response_model=ExpenseResponse)
def update_expense(
    expense_id: int,
    expense_data: ExpenseUpdate,
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    update_data = expense_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(expense, key, value)

    db.commit()
    db.refresh(expense)

    return expense

@router.delete("/{expense_id}")
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    db.delete(expense)
    db.commit()

    return {
        "message": "Expense deleted successfully"
    }
@router.post("/{expense_id}/splits", response_model=list[ExpenseSplitResponse])
def create_expense_splits(
    expense_id: int,
    split_data: ExpenseSplitRequest,
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    total_split = sum(split.amount for split in split_data.splits)

    if round(total_split, 2) != round(expense.amount, 2):
        raise HTTPException(
            status_code=400,
            detail="Total splits must equal expense amount"
        )

    new_splits = []

    for split in split_data.splits:
        new_split = ExpenseSplit(
            expense_id=expense_id,
            user_id=split.user_id,
            amount=split.amount
        )

        db.add(new_split)
        new_splits.append(new_split)

    db.commit()

    for split in new_splits:
        db.refresh(split)

    return new_splits

@router.get("/{expense_id}/splits", response_model=list[ExpenseSplitResponse])
def get_expense_splits(
    expense_id: int,
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id
    ).first()

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    splits = db.query(ExpenseSplit).filter(
        ExpenseSplit.expense_id == expense_id
    ).all()

    return splits

@router.put("/{expense_id}/splits/{split_id}/pay")
def mark_split_as_paid(
    expense_id: int,
    split_id: int,
    db: Session = Depends(get_db)
):
    split = db.query(ExpenseSplit).filter(
        ExpenseSplit.id == split_id,
        ExpenseSplit.expense_id == expense_id
    ).first()

    if split is None:
        raise HTTPException(
            status_code=404,
            detail="Expense split not found"
        )

    split.is_paid = True

    db.commit()
    db.refresh(split)

    return {
        "message": "Payment marked as paid successfully",
        "split_id": split.id,
        "user_id": split.user_id,
        "amount": split.amount,
        "is_paid": split.is_paid
    }
@router.get("/groups/{group_id}/balances")
def get_group_balances(
    group_id: int,
    db: Session = Depends(get_db)
):
    expenses = db.query(Expense).filter(
        Expense.group_id == group_id
    ).all()

    expense_ids = [expense.id for expense in expenses]

    if not expense_ids:
        return []

    splits = db.query(ExpenseSplit).filter(
        ExpenseSplit.expense_id.in_(expense_ids)
    ).all()

    balances = {}

    for expense in expenses:
        expense_splits = [
            split for split in splits
            if split.expense_id == expense.id
        ]

        if not expense_splits:
            continue

        payer_id = expense.paid_by

        if payer_id not in balances:
            balances[payer_id] = {
                "user_id": payer_id,
                "total_paid": 0,
                "total_owed": 0
            }

        balances[payer_id]["total_paid"] += expense.amount

    for split in splits:
        user_id = split.user_id

        if user_id not in balances:
            balances[user_id] = {
                "user_id": user_id,
                "total_paid": 0,
                "total_owed": 0
            }

        balances[user_id]["total_owed"] += split.amount

    result = []

    for user in balances.values():
        user["net_balance"] = (
            user["total_paid"] - user["total_owed"]
        )

        result.append(user)

    return result

@router.post("/settlements", response_model=SettlementResponse)
def create_settlement(
    settlement_data: SettlementCreate,
    db: Session = Depends(get_db)
):
    new_settlement = Settlement(
        group_id=settlement_data.group_id,
        from_user=settlement_data.from_user,
        to_user=settlement_data.to_user,
        amount=settlement_data.amount
    )

    db.add(new_settlement)
    db.commit()
    db.refresh(new_settlement)

    return new_settlement

@router.get("/groups/{group_id}/settlements", response_model=list[SettlementResponse])
def get_group_settlements(
    group_id: int,
    db: Session = Depends(get_db)
):
    settlements = db.query(Settlement).filter(
        Settlement.group_id == group_id
    ).all()

    return settlements