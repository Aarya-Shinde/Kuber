import csv
import json
import os
import shutil
from datetime import date as date_cls, datetime
from sqlalchemy import func, or_, and_
from sqlalchemy.orm import joinedload
from sqlalchemy.orm.attributes import set_committed_value
from db.init_db import get_session
from models import Account, AccountType, FinancialEvent, EventType, Allocation, Category, Asset, ShortcutPreset, RecurringBill


def add_account(name: str, account_type: str = "Bank", initial_balance: float = 0.0) -> int:
    session = get_session()
    try:
        clean_name = name.strip()
        existing = session.query(Account).filter(
            func.lower(Account.name) == clean_name.lower()
        ).first()
        if existing:
            raise ValueError(f"Account '{existing.name}' already exists.")

        acc = Account(name=clean_name, type=account_type, initial_balance=initial_balance)
        session.add(acc)
        session.commit()
        return acc.id
    finally:
        session.close()


def list_accounts(include_archived: bool = False) -> list[Account]:
    session = get_session()
    try:
        query = session.query(Account)
        if not include_archived:
            query = query.filter(Account.is_archived == False)  # noqa: E712
        return query.order_by(Account.name).all()
    finally:
        session.close()


def archive_account(account_id: int):
    session = get_session()
    try:
        acc = session.get(Account, account_id)
        if acc:
            acc.is_archived = True
            session.commit()
    finally:
        session.close()


def unarchive_account(account_id: int):
    session = get_session()
    try:
        acc = session.get(Account, account_id)
        if acc:
            acc.is_archived = False
            session.commit()
    finally:
        session.close()


def add_category(name: str, parent_id: int | None = None, icon: str | None = None, color: str | None = None) -> int:
    session = get_session()
    try:
        clean_name = name.strip()
        existing = session.query(Category).filter(
            func.lower(Category.name) == clean_name.lower()
        ).first()
        if existing:
            raise ValueError(f"Category '{existing.name}' already exists.")

        cat = Category(
            name=clean_name,
            parent_id=parent_id,
            icon=(icon.strip() or None) if icon else None,
            color=(color.strip() or None) if color else None,
        )
        session.add(cat)
        session.commit()
        return cat.id
    finally:
        session.close()


def list_categories_tree(include_archived: bool = False) -> list[dict]:
    session = get_session()
    try:
        query = session.query(Category)
        if not include_archived:
            query = query.filter(Category.is_archived == False)  # noqa: E712
        all_cats = query.all()
        by_parent: dict = {}
        for c in all_cats:
            by_parent.setdefault(c.parent_id, []).append(c)
        for children in by_parent.values():
            children.sort(key=lambda c: c.name)

        result = []

        def walk(parent_id, depth):
            for c in by_parent.get(parent_id, []):
                result.append({
                    "id": c.id,
                    "parent_id": c.parent_id,
                    "name": c.name,
                    "depth": depth,
                    "icon": c.icon,
                    "is_archived": c.is_archived
                })
                walk(c.id, depth + 1)

        walk(None, 0)
        return result
    finally:
        session.close()


def archive_category(category_id: int):
    session = get_session()
    try:
        cat = session.get(Category, category_id)
        if cat:
            cat.is_archived = True
            session.commit()
    finally:
        session.close()


def unarchive_category(category_id: int):
    session = get_session()
    try:
        cat = session.get(Category, category_id)
        if cat:
            cat.is_archived = False
            session.commit()
    finally:
        session.close()


def update_category_parent(category_id: int, new_parent_id: int | None):
    if category_id == new_parent_id:
        return
    session = get_session()
    try:
        cat = session.get(Category, category_id)
        if not cat:
            return
        
        # Guard against circular reference / cycle
        curr_id = new_parent_id
        while curr_id is not None:
            if curr_id == category_id:
                raise ValueError("Cannot move a category inside its own subcategory.")
            parent_obj = session.get(Category, curr_id)
            curr_id = parent_obj.parent_id if parent_obj else None
            
        cat.parent_id = new_parent_id
        session.commit()
    finally:
        session.close()



def add_asset(
    name: str,
    asset_type: str,
    purchase_value: float,
    purchase_date,
    current_value: float | None = None,
    quantity: float | None = None,
    interest_rate: float | None = None,
    compound_interest: bool = False,
) -> int:
    session = get_session()
    try:
        asset = Asset(
            name=name.strip(),
            type=asset_type,
            purchase_value=purchase_value,
            current_value=current_value if current_value is not None else purchase_value,
            purchase_date=purchase_date,
            quantity=quantity,
            interest_rate=interest_rate,
            compound_interest=compound_interest,
        )
        session.add(asset)
        session.commit()
        return asset.id
    finally:
        session.close()


def list_assets(include_liquidated: bool = False) -> list[Asset]:
    session = get_session()
    try:
        query = session.query(Asset)
        if not include_liquidated:
            query = query.filter(or_(Asset.is_liquidated == False, Asset.is_liquidated.is_(None)))  # noqa: E712
        assets = query.order_by(Asset.name).all()
        if include_liquidated:
            for asset in assets:
                if asset.is_liquidated and asset.current_value == 0:
                    proceeds = session.query(func.coalesce(func.sum(Allocation.amount), 0.0)).join(
                        FinancialEvent, Allocation.event_id == FinancialEvent.id
                    ).filter(
                        Allocation.asset_id == asset.id,
                        or_(
                            FinancialEvent.merchant_name.like("Asset Redemption (%"),
                            FinancialEvent.merchant_name.like("Asset Return Yield (%")
                        )
                    ).scalar()
                    set_committed_value(asset, "current_value", proceeds)
        return assets
    finally:
        session.close()


def update_asset_value(asset_id: int, new_value: float):
    session = get_session()
    try:
        asset = session.get(Asset, asset_id)
        if asset is None:
            raise ValueError(f"No asset with id {asset_id}")
        asset.current_value = new_value
        session.commit()
    finally:
        session.close()


def update_asset_details(
    asset_id: int,
    name: str,
    asset_type: str,
    purchase_value: float,
    current_value: float,
    quantity: float | None = None,
    interest_rate: float | None = None,
    compound_interest: bool = False,
):
    session = get_session()
    try:
        asset = session.get(Asset, asset_id)
        if asset is None:
            raise ValueError(f"No asset with id {asset_id}")
        asset.name = name.strip()
        asset.type = asset_type.strip()
        asset.purchase_value = purchase_value
        asset.current_value = current_value
        asset.quantity = quantity
        asset.interest_rate = interest_rate
        asset.compound_interest = compound_interest
        session.commit()
    finally:
        session.close()


def delete_asset(asset_id: int):
    session = get_session()
    try:
        session.query(Allocation).filter(Allocation.asset_id == asset_id).update({"asset_id": None})
        asset = session.get(Asset, asset_id)
        if asset:
            session.delete(asset)
            session.commit()
    finally:
        session.close()


def liquidate_asset(asset_id: int, account_id: int, sale_amount: float, notes: str | None = None) -> dict:
    session = get_session()
    try:
        asset = session.get(Asset, asset_id)
        if not asset:
            raise ValueError(f"Asset with ID {asset_id} not found")

        purchase_val = asset.purchase_value
        principal_returned = min(purchase_val, sale_amount)
        net_gain = sale_amount - purchase_val
        asset_name = asset.name
        asset_type = asset.type

        # 1. Log Principal Return as TRANSFER into the target account (satisfies NOT NULL constraint)
        if principal_returned > 0:
            tr_event = FinancialEvent(
                date=date_cls.today(),
                event_type=EventType.TRANSFER,
                amount=principal_returned,
                merchant_name=f"Asset Redemption ({asset_type})",
                notes=notes or f"Principal return from {asset_name}"
            )
            session.add(tr_event)
            session.flush()

            tr_alloc = Allocation(
                event_id=tr_event.id,
                account_id=account_id,
                to_account_id=account_id,
                asset_id=asset_id,
                amount=principal_returned
            )
            session.add(tr_alloc)

        # 2. Log Net Gain/Profit as INCOME into the target account (Only actual profit counts as income!)
        if net_gain > 0:
            yield_cat = session.query(Category).filter(
                func.lower(Category.name).like("%investment%") |
                func.lower(Category.name).like("%interest%") |
                func.lower(Category.name).like("%dividend%")
            ).first()

            inc_event = FinancialEvent(
                date=date_cls.today(),
                event_type=EventType.INCOME,
                amount=net_gain,
                merchant_name=f"Asset Return Yield ({asset_type})",
                notes=f"Interest / Profit earned on redemption of {asset_name}"
            )
            session.add(inc_event)
            session.flush()

            inc_alloc = Allocation(
                event_id=inc_event.id,
                account_id=account_id,
                category_id=yield_cat.id if yield_cat else None,
                asset_id=asset_id,
                amount=net_gain
            )
            session.add(inc_alloc)

        # 3. Soft delete / archive asset so transaction history remains intact
        asset.is_liquidated = True
        asset.current_value = sale_amount
        session.commit()

        return {
            "principal_returned": principal_returned,
            "net_gain": max(0.0, net_gain),
            "asset_name": asset_name
        }
    finally:
        session.close()



# Shortcut Presets CRUD
def add_shortcut_preset(name: str, icon: str, account_id: int, category_id: int, default_amount: float | None = None) -> int:
    session = get_session()
    try:
        preset = ShortcutPreset(
            name=name.strip(),
            icon=icon.strip() or "Preset",
            account_id=account_id,
            category_id=category_id,
            default_amount=default_amount
        )
        session.add(preset)
        session.commit()
        return preset.id
    finally:
        session.close()


def update_shortcut_preset(preset_id: int, name: str, icon: str, account_id: int, category_id: int, default_amount: float | None = None):
    session = get_session()
    try:
        preset = session.get(ShortcutPreset, preset_id)
        if preset:
            preset.name = name.strip()
            preset.icon = icon.strip()
            preset.account_id = account_id
            preset.category_id = category_id
            preset.default_amount = default_amount
            session.commit()
    finally:
        session.close()


def list_shortcut_presets() -> list[dict]:
    session = get_session()
    try:
        presets = session.query(ShortcutPreset).all()
        result = []
        for p in presets:
            result.append({
                "id": p.id,
                "name": p.name,
                "icon": p.icon,
                "default_amount": p.default_amount,
                "account_id": p.account_id,
                "account_name": p.account.name if p.account else "",
                "category_id": p.category_id,
                "category_name": p.category.name if p.category else ""
            })
        return result
    finally:
        session.close()


def delete_shortcut_preset(preset_id: int):
    session = get_session()
    try:
        preset = session.get(ShortcutPreset, preset_id)
        if preset:
            session.delete(preset)
            session.commit()
    finally:
        session.close()


# Recurring Bills CRUD & Radar
def add_recurring_bill(name: str, amount: float, due_day: int, account_id: int,
                       category_id: int | None = None, asset_id: int | None = None,
                       event_type: EventType = EventType.EXPENSE) -> int:
    session = get_session()
    try:
        bill = RecurringBill(
            name=name.strip(),
            amount=amount,
            due_day=due_day,
            account_id=account_id,
            category_id=category_id,
            asset_id=asset_id,
            event_type=event_type,
            is_active=True
        )
        session.add(bill)
        session.commit()
        return bill.id
    finally:
        session.close()


def list_recurring_bills() -> list[dict]:
    session = get_session()
    try:
        bills = session.query(RecurringBill).filter(RecurringBill.is_active == True).order_by(RecurringBill.due_day).all()  # noqa: E712
        result = []
        for b in bills:
            result.append({
                "id": b.id,
                "name": b.name,
                "amount": b.amount,
                "due_day": b.due_day,
                "account_id": b.account_id,
                "account_name": b.account.name if b.account else "",
                "category_id": b.category_id,
                "category_name": b.category.name if b.category else "",
                "asset_id": b.asset_id,
                "asset_name": b.asset.name if b.asset else "",
                "event_type": b.event_type.value if hasattr(b.event_type, 'value') else str(b.event_type)
            })
        return result
    finally:
        session.close()


def get_recurring_bill_by_id(bill_id: int) -> dict | None:
    session = get_session()
    try:
        b = session.get(RecurringBill, bill_id)
        if not b or not b.is_active:
            return None
        return {
            "id": b.id,
            "name": b.name,
            "amount": b.amount,
            "due_day": b.due_day,
            "account_id": b.account_id,
            "account_name": b.account.name if b.account else "",
            "category_id": b.category_id,
            "category_name": b.category.name if b.category else "",
            "asset_id": b.asset_id,
            "asset_name": b.asset.name if b.asset else "",
            "event_type": b.event_type.value if hasattr(b.event_type, 'value') else str(b.event_type)
        }
    finally:
        session.close()


def update_recurring_bill(bill_id: int, name: str, amount: float, due_day: int, account_id: int,
                          category_id: int | None = None, asset_id: int | None = None,
                          event_type: EventType = EventType.EXPENSE):
    session = get_session()
    try:
        b = session.get(RecurringBill, bill_id)
        if b:
            b.name = name.strip()
            b.amount = amount
            b.due_day = due_day
            b.account_id = account_id
            b.category_id = category_id
            b.asset_id = asset_id
            b.event_type = event_type
            session.commit()
    finally:
        session.close()


def delete_recurring_bill(bill_id: int):
    session = get_session()
    try:
        bill = session.get(RecurringBill, bill_id)
        if bill:
            bill.is_active = False
            session.commit()
    finally:
        session.close()


def get_upcoming_bills_radar() -> list[dict]:
    session = get_session()
    try:
        today = date_cls.today()
        current_year = today.year
        current_month = today.month
        month_prefix = f"{current_year:04d}-{current_month:02d}"

        bills = session.query(RecurringBill).filter(RecurringBill.is_active == True).all()  # noqa: E712
        result = []

        for b in bills:
            already_logged = session.query(FinancialEvent).filter(
                FinancialEvent.date.like(f"{month_prefix}%"),
                func.lower(FinancialEvent.merchant_name) == b.name.strip().lower()
            ).first()

            if not already_logged:
                due_day = min(b.due_day, 28 if current_month == 2 else 30)
                due_date = date_cls(current_year, current_month, due_day)
                days_diff = (due_date - today).days

                result.append({
                    "id": b.id,
                    "name": b.name,
                    "amount": b.amount,
                    "due_day": b.due_day,
                    "due_date": str(due_date),
                    "days_diff": days_diff,
                    "account_id": b.account_id,
                    "account_name": b.account.name if b.account else "",
                    "category_id": b.category_id,
                    "category_name": b.category.name if b.category else "",
                    "asset_id": b.asset_id,
                    "asset_name": b.asset.name if b.asset else "",
                    "event_type": b.event_type.value if hasattr(b.event_type, 'value') else str(b.event_type)
                })

        result.sort(key=lambda x: x["days_diff"])
        return result
    finally:
        session.close()


def confirm_pay_bill(bill_id: int) -> int:
    session = get_session()
    try:
        bill = session.get(RecurringBill, bill_id)
        if not bill:
            raise ValueError(f"Bill with ID {bill_id} not found")

        event_id = add_quick_event(
            event_date=date_cls.today(),
            event_type=bill.event_type,
            amount=bill.amount,
            account_id=bill.account_id,
            category_id=bill.category_id,
            asset_id=bill.asset_id,
            merchant_name=bill.name,
            notes="Logged via Recurring Bill Radar (Confirm Paid)"
        )
        return event_id
    finally:
        session.close()


def list_historical_merchants() -> list[str]:
    session = get_session()
    try:
        results = session.query(FinancialEvent.merchant_name).filter(
            FinancialEvent.merchant_name.isnot(None),
            FinancialEvent.merchant_name != ""
        ).distinct().order_by(FinancialEvent.merchant_name).all()
        return [r[0] for r in results if r[0]]
    finally:
        session.close()


def get_merchant_intelligence(merchant_query: str) -> dict | None:
    if not merchant_query or not merchant_query.strip():
        return None

    query_str = merchant_query.strip().lower()
    session = get_session()
    try:
        events = session.query(FinancialEvent).join(FinancialEvent.allocations).filter(
            func.lower(FinancialEvent.merchant_name).like(f"%{query_str}%")
        ).all()

        if events:
            categories_count = {}
            accounts_count = {}
            amounts = []

            for e in events:
                amounts.append(e.amount)
                for a in e.allocations:
                    if a.category_id:
                        categories_count[a.category_id] = categories_count.get(a.category_id, 0) + 1
                    if a.account_id:
                        accounts_count[a.account_id] = accounts_count.get(a.account_id, 0) + 1

            best_cat = max(categories_count, key=categories_count.get) if categories_count else None
            best_acc = max(accounts_count, key=accounts_count.get) if accounts_count else None
            avg_amt = round(sum(amounts) / len(amounts), 2) if amounts else 0.0

            cat_obj = session.get(Category, best_cat) if best_cat else None
            acc_obj = session.get(Account, best_acc) if best_acc else None

            return {
                "category_id": best_cat,
                "category_name": cat_obj.name if cat_obj else None,
                "account_id": best_acc,
                "account_name": acc_obj.name if acc_obj else None,
                "average_amount": avg_amt,
                "count": len(events),
                "source": "history"
            }

        travel_keywords = ["uber", "ola", "rapido", "cab", "irctc", "flight", "indigo", "metro", "bus", "train", "petrol", "fuel", "travel"]
        food_keywords = ["swiggy", "zomato", "mcdonald", "starbucks", "domino", "restaurant", "cafe", "tea", "coffee", "food"]
        grocery_keywords = ["dmart", "blinkit", "zepto", "instamart", "groceries", "supermarket", "bigbasket"]

        target_keyword_category = None
        if any(k in query_str for k in travel_keywords):
            target_keyword_category = "Travel"
        elif any(k in query_str for k in food_keywords):
            target_keyword_category = "Food"
        elif any(k in query_str for k in grocery_keywords):
            target_keyword_category = "Groceries"

        if target_keyword_category:
            matched_cat = session.query(Category).filter(
                func.lower(Category.name).like(f"%{target_keyword_category.lower()}%")
            ).first()
            if matched_cat:
                return {
                    "category_id": matched_cat.id,
                    "category_name": matched_cat.name,
                    "account_id": None,
                    "account_name": None,
                    "average_amount": None,
                    "count": 0,
                    "source": "keyword"
                }

        return None
    finally:
        session.close()


def add_quick_event(event_date, event_type: EventType, amount: float, account_id: int,
                    category_id: int | None = None, to_account_id: int | None = None,
                    asset_id: int | None = None, merchant_name: str | None = None, notes: str | None = None,
                    tags: str | None = None) -> int:
    return add_detailed_event(
        event_date=event_date,
        event_type=event_type,
        total_amount=amount,
        account_id=account_id,
        allocations_list=[{
            "category_id": category_id,
            "to_account_id": to_account_id,
            "asset_id": asset_id,
            "amount": amount
        }],
        merchant_name=merchant_name,
        notes=notes,
        tags=tags
    )


def add_detailed_event(event_date, event_type: EventType, total_amount: float, account_id: int | None = None,
                       allocations_list: list[dict] = None, merchant_name: str | None = None,
                       notes: str | None = None, tags: str | None = None) -> int:
    session = get_session()
    try:
        event = FinancialEvent(
            date=event_date,
            event_type=event_type,
            amount=total_amount,
            merchant_name=merchant_name,
            notes=notes,
            tags=tags
        )
        session.add(event)
        session.flush()

        if allocations_list is None:
            allocations_list = []

        for item in allocations_list:
            alloc = Allocation(
                event_id=event.id,
                account_id=item.get("account_id", account_id),
                to_account_id=item.get("to_account_id"),
                category_id=item.get("category_id"),
                asset_id=item.get("asset_id"),
                amount=item.get("amount", total_amount)
            )
            session.add(alloc)

            if event_type == EventType.INVESTMENT and item.get("asset_id"):
                target_asset = session.get(Asset, item["asset_id"])
                if target_asset:
                    target_asset.purchase_value += item.get("amount", total_amount)
                    target_asset.current_value += item.get("amount", total_amount)

        session.commit()
        return event.id
    finally:
        session.close()


def get_event_by_id(event_id: int) -> dict | None:
    session = get_session()
    try:
        event = session.query(FinancialEvent).options(
            joinedload(FinancialEvent.allocations).joinedload(Allocation.account),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.to_account),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.category),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.asset)
        ).filter(FinancialEvent.id == event_id).first()

        if not event:
            return None

        allocs = event.allocations
        alloc0 = allocs[0] if allocs else None

        return {
            "id": event.id,
            "date": event.date,
            "event_type": event.event_type.value if hasattr(event.event_type, 'value') else str(event.event_type),
            "amount": event.amount,
            "merchant_name": event.merchant_name or "",
            "notes": event.notes or "",
            "tags": event.tags or "",
            "account_id": alloc0.account_id if alloc0 else None,
            "to_account_id": alloc0.to_account_id if alloc0 else None,
            "category_id": alloc0.category_id if alloc0 else None,
            "asset_id": alloc0.asset_id if alloc0 else None,
            "allocations": [
                {
                    "category_id": a.category_id,
                    "to_account_id": a.to_account_id,
                    "asset_id": a.asset_id,
                    "amount": a.amount
                } for a in allocs
            ]
        }
    finally:
        session.close()


def update_detailed_event(event_id: int, event_date, event_type: EventType, total_amount: float, account_id: int,
                          allocations_list: list[dict], merchant_name: str | None = None,
                          notes: str | None = None, tags: str | None = None) -> int:
    session = get_session()
    try:
        event = session.get(FinancialEvent, event_id)
        if not event:
            raise ValueError(f"Event {event_id} not found")

        # Revert old asset increments if previous event type was INVESTMENT
        if event.event_type == EventType.INVESTMENT:
            for a in event.allocations:
                if a.asset_id:
                    ast = session.get(Asset, a.asset_id)
                    if ast:
                        ast.purchase_value = max(0.0, ast.purchase_value - a.amount)
                        ast.current_value = max(0.0, ast.current_value - a.amount)

        event.date = event_date
        event.event_type = event_type
        event.amount = total_amount
        event.merchant_name = merchant_name
        event.notes = notes
        event.tags = tags

        # Remove existing allocations
        for old_alloc in list(event.allocations):
            session.delete(old_alloc)
        session.flush()

        # Add new allocations
        for item in allocations_list:
            alloc = Allocation(
                event_id=event.id,
                account_id=account_id,
                to_account_id=item.get("to_account_id"),
                category_id=item.get("category_id"),
                asset_id=item.get("asset_id"),
                amount=item.get("amount", total_amount)
            )
            session.add(alloc)

            if event_type == EventType.INVESTMENT and item.get("asset_id"):
                ast = session.get(Asset, item["asset_id"])
                if ast:
                    ast.purchase_value += item.get("amount", total_amount)
                    ast.current_value += item.get("amount", total_amount)

        session.commit()
        return event.id
    finally:
        session.close()


def delete_event(event_id: int):
    session = get_session()
    try:
        event = session.get(FinancialEvent, event_id)
        if event:
            if event.event_type == EventType.INVESTMENT:
                for a in event.allocations:
                    if a.asset_id:
                        target_asset = session.get(Asset, a.asset_id)
                        if target_asset:
                            target_asset.purchase_value = max(0.0, target_asset.purchase_value - a.amount)
                            target_asset.current_value = max(0.0, target_asset.current_value - a.amount)

            session.delete(event)
            session.commit()
    finally:
        session.close()


def list_events(category: str | None = None, month: str | None = None, limit: int | None = None, asset_id: int | None = None) -> list[dict]:
    session = get_session()
    try:
        # Eager load allocations, accounts, categories, assets with joinedload to eliminate N+1 queries
        query = session.query(FinancialEvent).options(
            joinedload(FinancialEvent.allocations).joinedload(Allocation.account),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.to_account),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.category),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.asset)
        ).join(FinancialEvent.allocations).distinct()

        if category:
            query = query.join(Allocation.category).filter(Category.name == category)
        if month:
            query = query.filter(FinancialEvent.date.like(f"{month}%"))
        if asset_id is not None:
            query = query.filter(Allocation.asset_id == asset_id)
        
        events_query = query.order_by(FinancialEvent.date.desc(), FinancialEvent.id.desc())
        if limit is not None:
            events_query = events_query.limit(limit)
        events = events_query.all()
        result = []
        for e in events:
            allocs = e.allocations
            if len(allocs) > 1:
                cat_name = f"Split ({len(allocs)} categories)"
            elif allocs:
                alloc = allocs[0]
                cat_name = alloc.category.name if alloc and alloc.category else None
            else:
                cat_name = None

            alloc0 = allocs[0] if allocs else None
            acc_name = alloc0.account.name if alloc0 and alloc0.account else None
            to_acc_name = alloc0.to_account.name if alloc0 and alloc0.to_account else None
            asset_name = alloc0.asset.name if alloc0 and alloc0.asset else None

            result.append({
                "id": e.id,
                "date": str(e.date),
                "type": e.event_type.value if hasattr(e.event_type, 'value') else str(e.event_type),
                "amount": e.amount,
                "account": acc_name,
                "to_account": to_acc_name,
                "category": cat_name,
                "asset": asset_name,
                "merchant": e.merchant_name or "",
                "notes": e.notes or "",
                "tags": e.tags or "",
            })
        return result
    finally:
        session.close()


def get_events_for_date(date_str: str) -> list[dict]:
    session = get_session()
    try:
        events = session.query(FinancialEvent).options(
            joinedload(FinancialEvent.allocations).joinedload(Allocation.account),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.to_account),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.category),
            joinedload(FinancialEvent.allocations).joinedload(Allocation.asset)
        ).filter(FinancialEvent.date == date_str).order_by(FinancialEvent.id.desc()).all()
        result = []
        for e in events:
            allocs = e.allocations
            if len(allocs) > 1:
                cat_name = f"Split ({len(allocs)} categories)"
            elif allocs:
                alloc = allocs[0]
                cat_name = alloc.category.name if alloc and alloc.category else None
            else:
                cat_name = None

            alloc0 = allocs[0] if allocs else None
            acc_name = alloc0.account.name if alloc0 and alloc0.account else None
            to_acc_name = alloc0.to_account.name if alloc0 and alloc0.to_account else None
            asset_name = alloc0.asset.name if alloc0 and alloc0.asset else None

            result.append({
                "id": e.id,
                "date": str(e.date),
                "type": e.event_type.value if hasattr(e.event_type, 'value') else str(e.event_type),
                "amount": e.amount,
                "account": acc_name,
                "to_account": to_acc_name,
                "category": cat_name,
                "asset": asset_name,
                "merchant": e.merchant_name or "",
                "notes": e.notes or "",
                "tags": e.tags or "",
            })
        return result
    finally:
        session.close()


def get_calendar_month_activity(year: int, month: int) -> dict:
    session = get_session()
    try:
        month_prefix = f"{year:04d}-{month:02d}"
        events = session.query(FinancialEvent).filter(FinancialEvent.date.like(f"{month_prefix}%")).all()

        daily_map = {}
        for e in events:
            d_str = str(e.date)
            if d_str not in daily_map:
                daily_map[d_str] = {
                    "has_income": False,
                    "has_heavy": False,
                    "has_bill": False,
                    "has_transfer": False,
                    "total_expense": 0.0,
                    "total_income": 0.0
                }

            entry = daily_map[d_str]
            ev_type = e.event_type.value if hasattr(e.event_type, 'value') else str(e.event_type)

            if ev_type == "Income":
                entry["has_income"] = True
                entry["total_income"] += e.amount
            elif ev_type == "Expense":
                entry["total_expense"] += e.amount
                if entry["total_expense"] > 1000.0:
                    entry["has_heavy"] = True
                else:
                    entry["has_bill"] = True
            elif ev_type in ("Transfer", "Investment"):
                entry["has_transfer"] = True

        return daily_map
    finally:
        session.close()


def get_account_balance(account_id: int) -> float:
    session = get_session()
    try:
        account = session.get(Account, account_id)
        if not account:
            return 0.0

        initial = account.initial_balance

        outflows_query = session.query(func.coalesce(func.sum(Allocation.amount), 0.0)).join(
            FinancialEvent, Allocation.event_id == FinancialEvent.id
        ).filter(
            Allocation.account_id == account_id,
            or_(
                FinancialEvent.event_type == EventType.EXPENSE,
                FinancialEvent.event_type == EventType.INVESTMENT,
                and_(
                    FinancialEvent.event_type == EventType.TRANSFER,
                    or_(Allocation.to_account_id != account_id, Allocation.to_account_id.is_(None))
                )
            )
        )
        total_outflows = outflows_query.scalar() or 0.0

        inflows_query = session.query(func.coalesce(func.sum(Allocation.amount), 0.0)).join(
            FinancialEvent, Allocation.event_id == FinancialEvent.id
        ).filter(
            Allocation.account_id == account_id,
            FinancialEvent.event_type == EventType.INCOME
        )
        total_inflows = inflows_query.scalar() or 0.0

        transfer_inflows_query = session.query(func.coalesce(func.sum(Allocation.amount), 0.0)).join(
            FinancialEvent, Allocation.event_id == FinancialEvent.id
        ).filter(
            Allocation.to_account_id == account_id,
            FinancialEvent.event_type == EventType.TRANSFER
        )
        total_transfer_inflows = transfer_inflows_query.scalar() or 0.0

        return initial + total_inflows + total_transfer_inflows - total_outflows
    finally:
        session.close()


def balance_check(account_id: int, actual_balance: float) -> dict:
    calculated = get_account_balance(account_id)
    delta = actual_balance - calculated
    return {"calculated": calculated, "actual": actual_balance, "delta": delta}


def get_category_spending_breakdown(month: str | None = None) -> list[dict]:
    session = get_session()
    try:
        query = session.query(
            Category.name, func.sum(Allocation.amount).label("total")
        ).join(
            Allocation, Allocation.category_id == Category.id
        ).join(
            FinancialEvent, Allocation.event_id == FinancialEvent.id
        ).filter(
            FinancialEvent.event_type == EventType.EXPENSE
        )
        if month:
            query = query.filter(FinancialEvent.date.like(f"{month}%"))

        results = query.group_by(Category.name).order_by(func.sum(Allocation.amount).desc()).all()
        return [{"category": r[0], "amount": float(r[1])} for r in results]
    finally:
        session.close()


def get_income_breakdown(month: str | None = None) -> list[dict]:
    session = get_session()
    try:
        query = session.query(
            Category.name, func.sum(Allocation.amount).label("total")
        ).join(
            Allocation, Allocation.category_id == Category.id
        ).join(
            FinancialEvent, Allocation.event_id == FinancialEvent.id
        ).filter(
            FinancialEvent.event_type == EventType.INCOME
        )
        if month:
            query = query.filter(FinancialEvent.date.like(f"{month}%"))

        results = query.group_by(Category.name).order_by(func.sum(Allocation.amount).desc()).all()
        return [{"category": r[0], "amount": float(r[1])} for r in results]
    finally:
        session.close()


def get_monthly_cashflow() -> list[dict]:
    session = get_session()
    try:
        events = session.query(FinancialEvent).all()
        monthly = {}
        for e in events:
            m_str = str(e.date)[:7]
            if m_str not in monthly:
                monthly[m_str] = {"month": m_str, "income": 0.0, "expense": 0.0}

            ev_type = e.event_type.value if hasattr(e.event_type, 'value') else str(e.event_type)
            if ev_type == EventType.INCOME.value:
                monthly[m_str]["income"] += e.amount
            elif ev_type == EventType.EXPENSE.value:
                monthly[m_str]["expense"] += e.amount

        sorted_months = sorted(monthly.values(), key=lambda x: x["month"])
        return sorted_months
    finally:
        session.close()


def get_investment_dashboard_data() -> dict:
    session = get_session()
    try:
        events = session.query(FinancialEvent).options(
            joinedload(FinancialEvent.allocations)
        ).filter(
            FinancialEvent.date <= date_cls.today()
        ).order_by(FinancialEvent.date, FinancialEvent.id).all()

        monthly_investments = {}
        monthly_liquidation_income = {}
        for event in events:
            month = str(event.date)[:7]
            event_type = event.event_type.value if hasattr(event.event_type, "value") else str(event.event_type)

            for allocation in event.allocations:
                amount = allocation.amount or 0.0
                if event_type == EventType.INVESTMENT.value and allocation.asset_id is not None:
                    monthly_investments[month] = monthly_investments.get(month, 0.0) + amount
                elif (
                    event_type == EventType.INCOME.value
                    and allocation.asset_id is not None
                    and (event.merchant_name or "").startswith("Asset Return Yield (")
                ):
                    monthly_liquidation_income[month] = (
                        monthly_liquidation_income.get(month, 0.0) + amount
                    )

        current_month = date_cls.today().strftime("%Y-%m")
        known_months = (
            set(monthly_investments)
            | set(monthly_liquidation_income)
            | {current_month}
        )
        start_year, start_month = min(known_months).split("-")
        year, month_number = int(start_year), int(start_month)
        monthly_data = []

        while (year, month_number) <= (date_cls.today().year, date_cls.today().month):
            month = f"{year:04d}-{month_number:02d}"
            monthly_data.append({
                "month": month,
                "investment": monthly_investments.get(month, 0.0),
                "liquidation_income": monthly_liquidation_income.get(month, 0.0),
            })
            if month_number == 12:
                year += 1
                month_number = 1
            else:
                month_number += 1

        assets = session.query(Asset).filter(
            or_(Asset.is_liquidated == False, Asset.is_liquidated.is_(None))  # noqa: E712
        ).all()
        invested_by_type = {}
        for asset in assets:
            amount = asset.purchase_value or 0.0
            if amount > 0:
                asset_type = asset.type or "Other"
                invested_by_type[asset_type] = invested_by_type.get(asset_type, 0.0) + amount

        distribution = [
            {"name": asset_type, "amount": amount}
            for asset_type, amount in sorted(
                invested_by_type.items(),
                key=lambda item: item[1],
                reverse=True,
            )
        ]
        return {
            "monthly": monthly_data,
            "distribution": distribution,
        }
    finally:
        session.close()


def get_portfolio_summary() -> dict:
    session = get_session()
    try:
        accounts = session.query(Account).filter(Account.is_archived == False).all()  # noqa: E712
        total_cash = 0.0
        available_cash = 0.0
        for account in accounts:
            balance = get_account_balance(account.id)
            total_cash += balance
            if account.type != AccountType.CREDIT_CARD.value:
                available_cash += balance

        assets = session.query(Asset).filter(
            or_(Asset.is_liquidated == False, Asset.is_liquidated.is_(None))  
        ).all()
        total_assets_purchase = sum(a.purchase_value for a in assets)
        total_assets_current = sum(a.current_value for a in assets)

        net_worth = total_cash + total_assets_current
        return {
            "total_cash": total_cash,
            "available_cash": available_cash,
            "total_assets_purchase": total_assets_purchase,
            "total_assets_current": total_assets_current,
            "asset_gain": total_assets_current - total_assets_purchase,
            "net_worth": net_worth
        }
    finally:
        session.close()


def get_sankey_data(month: str | None = None) -> dict:
    session = get_session()
    try:
        query = session.query(FinancialEvent).join(FinancialEvent.allocations)
        if month:
            query = query.filter(FinancialEvent.date.like(f"{month}%"))
        events = query.distinct().all()

        inflow_links = {}
        expense_links = {}
        other_outflow_links = {}

        for e in events:
            ev_type = e.event_type.value if hasattr(e.event_type, 'value') else str(e.event_type)

            for alloc in e.allocations:
                acc_name = alloc.account.name if alloc.account else "Account"
                alloc_amt = alloc.amount

                if ev_type == "Income":
                    source_name = f"Inflow: {e.merchant_name or (alloc.category.name if alloc.category else 'Income')}"
                    key = (source_name, acc_name)
                    inflow_links[key] = inflow_links.get(key, 0.0) + alloc_amt

                elif ev_type == "Expense":
                    cat_name = alloc.category.name if alloc.category else "Other Expense"
                    key = (acc_name, cat_name)
                    expense_links[key] = expense_links.get(key, 0.0) + alloc_amt

                elif ev_type == "Transfer":
                    to_acc_name = alloc.to_account.name if alloc.to_account else "Other Account"
                    target_name = f"Transfer: {to_acc_name}"
                    key = (acc_name, target_name)
                    other_outflow_links[key] = other_outflow_links.get(key, 0.0) + alloc_amt

                elif ev_type == "Investment":
                    asset_name = f"Asset: {alloc.asset.name}" if alloc.asset else "Asset"
                    key = (acc_name, asset_name)
                    other_outflow_links[key] = other_outflow_links.get(key, 0.0) + alloc_amt

        # Smart Grouping to prevent node explosion and text overlap in large datasets
        final_links_dict = {}

        # 1. Top 6 Inflows
        sorted_inflows = sorted(inflow_links.items(), key=lambda x: x[1], reverse=True)
        for idx, ((src, tgt), val) in enumerate(sorted_inflows):
            if idx < 6:
                final_links_dict[(src, tgt)] = final_links_dict.get((src, tgt), 0.0) + val
            else:
                final_links_dict[("Inflow: Other Sources", tgt)] = final_links_dict.get(("Inflow: Other Sources", tgt), 0.0) + val

        # 2. Top 8 Expenses
        sorted_expenses = sorted(expense_links.items(), key=lambda x: x[1], reverse=True)
        for idx, ((src, tgt), val) in enumerate(sorted_expenses):
            if idx < 8:
                final_links_dict[(src, tgt)] = final_links_dict.get((src, tgt), 0.0) + val
            else:
                final_links_dict[(src, "Other Expenses (Combined)")] = final_links_dict.get((src, "Other Expenses (Combined)"), 0.0) + val

        # 3. Top 5 Transfers / Investments
        sorted_others = sorted(other_outflow_links.items(), key=lambda x: x[1], reverse=True)
        for idx, ((src, tgt), val) in enumerate(sorted_others):
            if idx < 5:
                final_links_dict[(src, tgt)] = final_links_dict.get((src, tgt), 0.0) + val
            else:
                final_links_dict[(src, "Other Transfers / Assets")] = final_links_dict.get((src, "Other Transfers / Assets"), 0.0) + val

        nodes_set = set()
        for (src, tgt) in final_links_dict.keys():
            nodes_set.add(src)
            nodes_set.add(tgt)

        nodes = [{"name": name} for name in nodes_set]
        links = [{"source": src, "target": tgt, "value": round(val, 2)} for (src, tgt), val in final_links_dict.items()]

        return {"nodes": nodes, "links": links}
    finally:
        session.close()


# EXPORT & BACKUP UTILITIES
def export_ledger_to_csv(filepath: str) -> bool:
    events = list_events()
    if not events:
        return False

    redact = False
    try:
        import utils.security as sec
        redact = sec.get_security_config().get("redact_export_default", True)
    except Exception:
        pass

    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Date", "Type", "Amount (INR)", "Account / From", "Category / Destination / Asset", "Merchant", "Notes", "Tags"])
        for e in events:
            dest = e["category"] or e["to_account"] or e["asset"] or ""
            acc = e["account"] or ""
            merchant = e["merchant"] or ""
            notes = e["notes"] or ""
            
            if redact:
                # Redact account numbers and sensitive identifiers
                import re
                acc = re.sub(r'\d+', '••••', acc)
                if len(acc.replace('••••', '').strip()) < 2:
                    acc = "Bank Account [REDACTED]"
                merchant = "Merchant [REDACTED]" if merchant and len(merchant) > 3 else merchant
                notes = "[REDACTED BY KUBER PRIVACY SHIELD]" if notes else ""

            writer.writerow([e["id"], e["date"], e["type"], e["amount"], acc, dest, merchant, notes, e["tags"]])
    return True


def export_ledger_to_json(filepath: str) -> bool:
    events = list_events()
    redact = False
    try:
        import utils.security as sec
        redact = sec.get_security_config().get("redact_export_default", True)
    except Exception:
        pass
        
    if redact:
        import re
        for e in events:
            if e.get("account"):
                e["account"] = re.sub(r'\d+', '••••', str(e["account"]))
            if e.get("merchant"):
                e["merchant"] = "Merchant [REDACTED]"
            if e.get("notes"):
                e["notes"] = "[REDACTED BY KUBER PRIVACY SHIELD]"

    with open(filepath, mode="w", encoding="utf-8") as f:
        json.dump(events, f, indent=2)
    return True


def create_database_backup(backup_dir: str | None = None) -> str:
    try:
        import utils.security as sec
        ok, msg = sec.create_backup(custom_dir=backup_dir, encrypt=True)
        if ok:
            return msg.split("\n")[-1] if "\n" in msg else msg
    except Exception:
        pass

    from utils.paths import DB_PATH, BACKUPS_DIR
    db_file = DB_PATH
    if not os.path.exists(db_file):
        return ""

    if not backup_dir:
        backup_dir = BACKUPS_DIR
    os.makedirs(backup_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = os.path.join(backup_dir, f"kuber_backup_{timestamp}.sqlite")
    shutil.copy2(db_file, backup_file)
    return backup_file


def import_ledger_data(events: list[dict]) -> tuple[int, int]:
    session = get_session()
    imported_count = 0
    skipped_count = 0
    
    try:
        accounts_cache = {a.name.lower(): a.id for a in session.query(Account).all()}
        categories_cache = {c.name.lower(): c.id for c in session.query(Category).all()}
        assets_cache = {a.name.lower(): a.id for a in session.query(Asset).all()}
        
        def get_acc_id(name: str):
            if not name: return None
            key = name.lower()
            if key not in accounts_cache:
                new_acc = Account(name=name, type=AccountType.BANK.value, initial_balance=0.0)
                session.add(new_acc)
                session.flush()
                accounts_cache[key] = new_acc.id
            return accounts_cache[key]

        def get_cat_id(name: str):
            if not name: return None
            if str(name).startswith("Split ("): return None
            key = name.lower()
            if key not in categories_cache:
                new_cat = Category(name=name)
                session.add(new_cat)
                session.flush()
                categories_cache[key] = new_cat.id
            return categories_cache[key]

        def get_asset_id(name: str):
            if not name: return None
            key = name.lower()
            if key not in assets_cache:
                new_asset = Asset(name=name, type="Other", purchase_value=0.0, current_value=0.0, purchase_date=date_cls.today())
                session.add(new_asset)
                session.flush()
                assets_cache[key] = new_asset.id
            return assets_cache[key]

        for e in events:
            raw_type = str(e.get("type", "")).strip()
            try:
                ev_type = EventType(raw_type)
            except ValueError:
                skipped_count += 1
                continue
                
            raw_date = e.get("date", "")
            try:
                ev_date = datetime.strptime(str(raw_date).strip(), "%Y-%m-%d").date()
            except ValueError:
                skipped_count += 1
                continue
                
            try:
                amount = float(e.get("amount", 0.0))
            except (ValueError, TypeError):
                skipped_count += 1
                continue

            if amount <= 0:
                skipped_count += 1
                continue

            acc_name = e.get("account")
            to_acc_name = e.get("to_account")
            cat_name = e.get("category")
            asset_name = e.get("asset")

            if "csv_dest" in e:
                dest = e["csv_dest"]
                if ev_type == EventType.TRANSFER:
                    to_acc_name = dest
                elif ev_type == EventType.INVESTMENT:
                    asset_name = dest
                else:
                    cat_name = dest
            
            if acc_name == "Bank Account [REDACTED]":
                skipped_count += 1
                continue

            acc_id = get_acc_id(acc_name)
            to_acc_id = get_acc_id(to_acc_name) if ev_type == EventType.TRANSFER else None
            cat_id = get_cat_id(cat_name) if ev_type not in (EventType.TRANSFER, EventType.INVESTMENT) else None
            asset_id = get_asset_id(asset_name) if ev_type == EventType.INVESTMENT else None

            if not acc_id:
                skipped_count += 1
                continue

            merchant = str(e.get("merchant", "")).strip()
            notes = str(e.get("notes", "")).strip()
            tags = str(e.get("tags", "")).strip()
            
            new_ev = FinancialEvent(
                date=ev_date,
                event_type=ev_type,
                amount=amount,
                merchant_name=merchant or None,
                notes=notes or None,
                tags=tags or None
            )
            session.add(new_ev)
            session.flush()

            alloc = Allocation(
                event_id=new_ev.id,
                account_id=acc_id,
                to_account_id=to_acc_id,
                category_id=cat_id,
                asset_id=asset_id,
                amount=amount
            )
            session.add(alloc)

            if ev_type == EventType.INVESTMENT and asset_id:
                target_asset = session.get(Asset, asset_id)
                if target_asset:
                    target_asset.purchase_value += amount
                    target_asset.current_value += amount

            imported_count += 1
        
        session.commit()
        return imported_count, skipped_count
    except Exception as ex:
        session.rollback()
        raise ex
    finally:
        session.close()


def import_ledger_from_json(filepath: str) -> tuple[int, int]:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("JSON file does not contain a list of transactions.")
    return import_ledger_data(data)


def import_ledger_from_csv(filepath: str) -> tuple[int, int]:
    events = []
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            events.append({
                "date": row.get("Date"),
                "type": row.get("Type"),
                "amount": row.get("Amount (INR)"),
                "account": row.get("Account / From"),
                "csv_dest": row.get("Category / Destination / Asset"),
                "merchant": row.get("Merchant"),
                "notes": row.get("Notes"),
                "tags": row.get("Tags")
            })
    return import_ledger_data(events)
