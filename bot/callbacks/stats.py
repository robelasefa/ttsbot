import datetime
from dataclasses import asdict

from ptbstats import SimpleStats
from ptbstats._simplestats import _Record as BaseRecord
from telegram.ext import Application, ContextTypes


class BotStats(SimpleStats):
    """Customized statistics class for ttsbot."""

    def store_data(self, context: ContextTypes.DEFAULT_TYPE) -> None:
        """
        Stores statistics data for the current command in bot data.

        Since we are using MongoDB as the bot's persistence, and `BSON` documents must have only
        string keys, we need to convert the keys to str before storing.
        """
        # Convert `datetime.date` keys to strings and sets to lists before storing
        str_records = {
            date.strftime("%Y-%m-%d"): {**asdict(record), "user_ids": list(record.user_ids)}
            for date, record in self.records.items()
        }
        context.bot_data.setdefault("bot_stats", {})[self.command] = str_records

    def load_data(self, application: Application) -> None:
        """
        Loads statistics data for the current command from bot data if available.

        Since we are using MongoDB as the bot's persistence, and `BSON` documents must have only
        string keys, we need to convert the keys back to `datetime.date` after loading.
        """
        bot_stats = application.bot_data.get("bot_stats", {})
        str_records = bot_stats.get(self.command, {})

        try:
            # Convert string keys back to `datetime.date` and lists back to sets
            self.records = {}
            for date_str, record_str in str_records.items():
                date_key = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                # Extract `user_ids` and remove it from `record_str` before passing to `BaseRecord`
                user_ids = set(record_str.pop("user_ids"))
                self.records[date_key] = BaseRecord(**record_str, user_ids=user_ids)
        except (TypeError, ValueError):
            self.records = {}
