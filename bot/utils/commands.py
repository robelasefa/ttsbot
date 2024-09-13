from typing import List, Optional

from telegram import BotCommand


def build_command_list(private: bool = False, admins: bool = False) -> Optional[List[BotCommand]]:
    """
    Generates a list of `BotCommand` objects representing the available commands for the bot.
    """
    base_commands = [
        BotCommand("start", "✨ Start"),
        BotCommand("register", "👨‍🏫 Register"),
        BotCommand("profile", "👤 Profile"),
        BotCommand("settings", "⚙ Settings"),
        BotCommand("help", "❓ Help"),
    ]
    admin_command = [BotCommand("admin", "👨‍💻 Admin")]

    if private and admins:
        return list(base_commands + admin_command)
    if private:
        return base_commands
    return None
