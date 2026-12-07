"""
Delete all stored honeypot events and re-import them from cowrie.json.

Use this once after updating the code, because old rows were saved with the
attacker's SOURCE port instead of the TARGET port and without severity/geo data.

    python reset_logs.py
"""
from backend.config import Config

Config.SCHEDULER_ENABLED = False  # don't start the background job for this script

from app import create_app  # noqa: E402
from backend.database import db  # noqa: E402
from backend.models import AttackLog  # noqa: E402
from backend.services.scheduler_service import scheduler_service  # noqa: E402

if __name__ == "__main__":
    answer = input("This deletes every row in attack_logs and re-imports from cowrie.json. Type YES to continue: ")
    if answer.strip() != "YES":
        print("Cancelled.")
        raise SystemExit(0)

    app = create_app(start_scheduler=False)
    with app.app_context():
        deleted = AttackLog.query.delete()
        db.session.commit()
        print(f"Deleted {deleted} old rows.")
        scheduler_service.cowrie_service.reset_state()
        inserted = scheduler_service.cowrie_service.process_log_file()
        print(f"Re-imported {inserted} events from {scheduler_service.cowrie_service.local_log_path}")
