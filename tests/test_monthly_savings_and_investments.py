import importlib
import os
import tempfile
import unittest
from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db import queries
from models import Account, AccountType, Allocation, Asset, Base, EventType, FinancialEvent


class MonthlySavingsInvestmentTests(unittest.TestCase):
    def setUp(self):
        handle, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        self.engine = create_engine("sqlite:///" + self.db_path.replace("\\", "/"))
        Base.metadata.create_all(self.engine)
        self.db_module = importlib.import_module("db.init_db")
        self.original_session_local = self.db_module.SessionLocal
        self.db_module.SessionLocal = sessionmaker(bind=self.engine)

    def tearDown(self):
        self.db_module.SessionLocal = self.original_session_local
        self.engine.dispose()
        os.remove(self.db_path)

    def test_investments_exclude_transfers_and_distribution_excludes_liquidated_assets(self):
        session = self.db_module.SessionLocal()
        try:
            bank = Account(name="Bank", type=AccountType.BANK.value, initial_balance=1000)
            asset = Asset(
                name="Registered stock",
                type="Stocks / Equity",
                purchase_value=200,
                current_value=200,
                purchase_date=date.today(),
            )
            rd_asset = Asset(
                name="Current RD",
                type="RD",
                purchase_value=600,
                current_value=620,
                purchase_date=date.today(),
            )
            liquidated_asset = Asset(
                name="Past FD",
                type="FD",
                purchase_value=1000,
                current_value=1100,
                purchase_date=date.today(),
                is_liquidated=True,
            )
            session.add_all([bank, asset, rd_asset, liquidated_asset])
            session.flush()

            event_date = date.today()

            def add_event(
                event_type,
                amount,
                account_id,
                to_account_id=None,
                asset_id=None,
                merchant_name=None,
            ):
                event = FinancialEvent(
                    date=event_date,
                    event_type=event_type,
                    amount=amount,
                    merchant_name=merchant_name,
                )
                session.add(event)
                session.flush()
                session.add(Allocation(
                    event_id=event.id,
                    account_id=account_id,
                    to_account_id=to_account_id,
                    asset_id=asset_id,
                    amount=amount,
                ))

            add_event(EventType.INCOME, 500, bank.id)
            add_event(EventType.TRANSFER, 400, bank.id, bank.id)
            add_event(EventType.INVESTMENT, 200, bank.id, asset_id=asset.id)
            add_event(EventType.INVESTMENT, 50, bank.id)
            add_event(
                EventType.INCOME,
                75,
                bank.id,
                asset_id=liquidated_asset.id,
                merchant_name="Asset Return Yield (FD)",
            )
            add_event(
                EventType.INCOME,
                25,
                bank.id,
                asset_id=asset.id,
                merchant_name="Dividend",
            )
            session.commit()
        finally:
            session.close()

        data = queries.get_investment_dashboard_data()
        current_month = next(
            item for item in data["monthly"]
            if item["month"] == date.today().strftime("%Y-%m")
        )

        self.assertAlmostEqual(current_month["investment"], 200)
        self.assertAlmostEqual(current_month["liquidation_income"], 75)
        self.assertEqual(
            data["distribution"],
            [
                {"name": "RD", "amount": 600},
                {"name": "Stocks / Equity", "amount": 200},
            ],
        )


if __name__ == "__main__":
    unittest.main()
