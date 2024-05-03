import asyncio
from typing import Dict, Tuple, cast

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    PrefixHandler,
    filters,
)

from components.core.functions.database import get_all_tutors
from components.core.functions.decorators import typing, wait
from components.modules.notification_channels import notify_via_telegram
from components.utils.constants import ADMIN_USER_CHAT_IDS
from components.utils.keyboard import arrange_menu


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message with available admin commands and help information."""
    message = update.message

    commands_section = "\n".join(
        f"• <code>/{command}</code> - {description}"
        for command, description in [
            ("broadcast", "Broadcast a message to all users."),
            ("notify_bot_update", "Notify bot users of updates."),
            ("button", "Create messages with inline buttons."),
            ("admin", "Access assistance on managing the bot."),
        ]
    )

    special_commands_section = "\n".join(
        f"• <code>!{command}</code> - {description}"
        for command, description in [
            ("maintenance", "Toggle the bot's maintenance mode."),
            ("stop", "Turn off the bot."),
        ]
    )

    admin_help_message = (
        f"<b>{context.bot.first_name} Control Center</b>\n\n"
        f"<b>Commands</b>\n"
        f"{commands_section}\n\n"
        f"<b>Special Commands</b>\n"
        f"{special_commands_section}"
    )
    await message.reply_html(admin_help_message)


@typing
async def maintenance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle maintenance mode functionality for the bot."""
    message = update.message
    query = update.callback_query
    is_message = not query
    maintenance_mode = context.bot_data.get("bot_under_maintenance", False)

    text = (
        "Maintenance mode is currently "
        f"<strong>{"enabled" if maintenance_mode else "disabled"}</strong>."
    )
    reply_markup = InlineKeyboardMarkup.from_column(
        [
            InlineKeyboardButton(
                f"Turn {"off" if maintenance_mode else "on"}",
                callback_data=f"MAINTENANCE yes 1",
            ),
            InlineKeyboardButton("Cancel", callback_data="MAINTENANCE no _"),
        ]
    )

    # Handle message-based interaction
    if is_message:
        await message.reply_html(text, reply_markup=reply_markup)

    # Handle callback query interaction
    else:
        await query.answer()
        _, action, press = query.data.split()

        if action == "yes":
            if press == "2":  # Confirmed action
                context.bot_data["bot_under_maintenance"] = not context.bot_data["bot_under_maintenance"]
                maintenance_mode = not context.bot_data["bot_under_maintenance"]

                await query.edit_message_text(
                    text, parse_mode=ParseMode.HTML, reply_markup=reply_markup
                )
            else:  # Confirmation prompt (press once more)
                text = f"Confirm turning <b>{"off" if maintenance_mode else "on"}</b> maintenance mode:"
                reply_markup = InlineKeyboardMarkup.from_button(
                    InlineKeyboardButton(
                        "⚠️ Tap again to confirm", callback_data="MAINTENANCE yes 2"
                    )
                )
                try:
                    await query.edit_message_text(
                        text, parse_mode=ParseMode.HTML, reply_markup=reply_markup
                    )
                except BadRequest as exc:
                    # Ignore admins clicking the button too quickly
                    if "Message is not modified" not in exc.message:
                        raise exc
        else:
            await query.delete_message()


@wait(randomize=True)
@typing
async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the `!stop` command or callback query to stop the bot."""
    message = update.message
    query = update.callback_query
    is_message = not query

    # Handle message-based interaction
    if is_message:
        reply_markup = InlineKeyboardMarkup.from_row(
            [
                InlineKeyboardButton("Yes", callback_data="STOP_BOT yes 1"),
                InlineKeyboardButton("No", callback_data="STOP_BOT no _"),
            ]
        )
        await message.reply_html(
            "This will <strong>STOP</strong> the bot. Are you sure you want to proceed?",
            reply_markup=reply_markup,
        )

    # Handle callback query interaction
    else:
        await query.answer()
        _, action, press = query.data.split()

        if action == "yes":
            if press == "2":  # Confirmed action
                await query.edit_message_text(
                    "<strong>Shutting down...</strong>", parse_mode=ParseMode.HTML
                )
                context.application.stop_running()
            else:  # Confirmation prompt (press once more)
                reply_markup = InlineKeyboardMarkup.from_button(
                    InlineKeyboardButton("⚠️ Tap again to confirm", callback_data="STOP_BOT yes 2")
                )
                try:
                    await query.edit_message_reply_markup(reply_markup=reply_markup)
                except BadRequest as exc:
                    # Ignore admins clicking the button too quickly
                    if "Message is not modified" not in exc.message:
                        raise exc
        else:
            await query.delete_message()


# Add this once bot persistence is implemeted
# @wait(randomize=True, sleep=2)
# @typing
# async def restart(_: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#    """
#   Restart the bot by stopping the current application and potentially triggering
#   a restart script. This function assumes a separate script or mechanism is
#   responsible for restarting the bot process after stopping the current application.
#   """
#     chat = update.effective_chat
#     context.bot_data["restart"] = True

#     await context.bot.send_message(
#         chat.id, text="<strong>Restarting...</strong>", parse_mode=ParseMode.HTML
#     )
#     context.application.stop_running()

#     # # `main.py`
#     # import os
#     # import sys
#     # if app.bot_data["restart"]:
#     #     os.execl(sys.executable, sys.executable, *sys.argv)

#     # app.bot_data["restart"] = False
#     # app.add_handler(CommandHandler("restart", restart))


@typing
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Allows admins to create messages with inline buttons."""
    message = update.message
    replied_message = message.reply_to_message
    button_args = context.args

    if not button_args or not replied_message:
        await message.reply_html(
            "Please use the command by replying to a message where you "
            "want to attach buttons.\n\n"
            "<b>Usage</b>: <code>/button --btn=[&lt;btn1_text&gt;, &lt;btn1_url&gt;] | "
            "--btn=[&lt;btn2_text&gt;, &lt;btn2_url&gt;]</code>"
        )
        return

    buttons_info = []
    button_args = " ".join(button_args).split(" | ")
    for arg in button_args:
        if arg.startswith("--btn="):
            button_args = arg.split("=")[1].strip("[]").split(", ")
            if len(button_args) == 2:
                buttons_info.append((button_args[0], button_args[1]))

    # Handle errors or empty buttons list
    if not buttons_info:
        await message.reply_text(
            "Something went wrong while trying to create inline buttons. Please try again."
        )
        return

    # Create inline buttons and arrange them
    buttons = [
        InlineKeyboardButton(button_text, url=button_url)
        for button_text, button_url in buttons_info
    ]
    menu = arrange_menu(buttons, 2)

    if not replied_message.photo:
        await message.reply_html(
            text=replied_message.text_html,
            reply_markup=InlineKeyboardMarkup(menu),
        )
    else:
        await message.reply_photo(
            photo=replied_message.photo[-1].file_id,
            caption=replied_message.text_html,
            reply_markup=InlineKeyboardMarkup(menu),
            parse_mode=ParseMode.HTML,
        )


@typing
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the `/broadcast` command for sending messages to tutors."""
    message = update.effective_message

    # Check if the reply exists
    if not message.reply_to_message:
        usage_message = (
            "To broadcast a message, reply to the message you want to share "
            "with the /broadcast command. You can include <code>{user}</code> "
            "to insert the recipient's name dynamically.\n\n"
            "For additional options, use these arguments in your reply:\n"
            "• <code><b>--pin</b></code>: Pin the message in recipient chats.\n"
            "• <code><b>--target_user=&lt;user_id&gt;</b></code>: Send only to specific users."
        )
        await message.reply_html(usage_message)
        return

    # Extract message and arguments
    broadcast_message = message.reply_to_message
    broadcast_args = context.args

    # Parse broadcast configuration
    if broadcast_args:
        pin = "--pin" in broadcast_args
        target_user_ids = [
            int(arg.split("=")[1]) for arg in broadcast_args if arg.startswith("--target_user=")
        ]
        broadcast_config = {"pin": pin, "target_user_ids": target_user_ids}
    else:
        broadcast_config = {}

    # Confirmation message with target scope
    target_user_ids = broadcast_config.get("target_user_ids")
    if target_user_ids:
        user_count = len(target_user_ids)
        target_scope = f"{user_count} {'users' if user_count > 1 else 'user'}"
    else:
        target_scope = "all users"

    reply_markup = InlineKeyboardMarkup.from_row(
        [
            InlineKeyboardButton(
                "Yes", callback_data=(broadcast_message, broadcast_config, "BROADCAST yes")
            ),
            InlineKeyboardButton(
                "No", callback_data=(broadcast_message, broadcast_config, "BROADCAST no")
            ),
        ]
    )
    await broadcast_message.reply_text(
        f"You're about to send this message to {target_scope}, is that correct?",
        reply_markup=reply_markup,
        do_quote=True,
    )


@typing
async def broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle callback queries for broadcast messages."""
    query = update.callback_query

    await query.answer()
    broadcast_message, broadcast_config, data = cast(Tuple[Message, Dict, str], query.data)
    _, press = data.split()

    if press == "yes":
        # Determine target user IDs
        user_ids = broadcast_config.get("target_user_ids", [])
        if not user_ids:
            user_ids = [user["tutor_id"] for user in (await get_all_tutors()) or []]

        if not user_ids:
            # No target users found
            await query.edit_message_text("No target users to broadcast to!")
            return

        # Prepare notification data
        photo_file_id = broadcast_message.photo[-1].file_id if broadcast_message.photo else None
        notification = {
            "text": (
                broadcast_message.caption_html if photo_file_id else broadcast_message.text_html
            ),
            "reply_markup": broadcast_message.reply_markup,
            "photo_file_id": photo_file_id,
        }

        # Broadcast message asynchronously to all users
        try:
            context.application.create_task(
                asyncio.gather(
                    *(
                        notify_via_telegram(
                            user_id=user_id,
                            notification=notification,
                            reason="broadcast message",
                            context=context,
                            pin=broadcast_config.get("pin"),
                        )
                        for user_id in user_ids
                    )
                )
            )
        except Exception as exc:
            error_message = (
                f"Something went wrong while trying to broadcast your message.\n\nError:\n{exc}"
            )

            await query.edit_message_text(error_message)
        else:
            await query.edit_message_text(
                text="✅ Your <b>message</b> has been broadcasted sucessfully!",
                parse_mode=ParseMode.HTML,
            )
            return

    else:
        await query.delete_message()

@typing
async def notify_bot_update(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a notification to tutors about a bot update."""
    message = update.message

    if not context.args:
        usage_message = (
            "<b>Usage</b>: <code>/notify_bot_update --url=&lt;telegraph_url&gt;</code>\n\n"
            "If you want to attach a photo to the notification, reply to it with the command."
        )
        await message.reply_html(usage_message)
        return
    elif not next((arg.startswith("--url=") for arg in context.args), False):
        message.reply_text("Please include a URL for the button.")
        return

    # Extract bot update URL and attached photo
    bot_update_args = context.args
    replied_message = message.reply_to_message
    bot_update_url = next(
        (arg.split("=")[1] for arg in bot_update_args if arg.startswith("--url=")), None
    )

    reply_markup = InlineKeyboardMarkup.from_button(
        InlineKeyboardButton("⚡ See Update", url=bot_update_url, callback_data="UNPIN_ONCLICK")
    )

    # Prepare notification data
    photo_file_id = (
        replied_message.photo[-1].file_id if (replied_message and replied_message.photo) else None
    )
    notification = {
        "text": f"<b>{context.bot.first_name}</b> is just updated!",
        "reply_markup": reply_markup,
        "photo_file_id": photo_file_id,
    }
    users = await get_all_tutors()
    user_ids = [user["tutor_id"] for user in users]

    # Broadcast message asynchronously to all users
    try:
        context.application.create_task(
            asyncio.gather(
                *(
                    notify_via_telegram(
                        user_id=user_id,
                        notification=notification,
                        reason="bot update",
                        context=context,
                        pin=True,
                    )
                    for user_id in user_ids
                )
            )
        )
    except Exception as exc:
        error_message = (
            f"Something went wrong while trying to send bot update notification.\n\nError:\n{exc}"
        )
        await message.reply_text(error_message)
    else:
        await message.reply_text("✅ Bot update notification has been sent successfully!")
        return


admin_help_handler = CommandHandler("admin", admin, filters.Chat(ADMIN_USER_CHAT_IDS))

maintenance_handler = PrefixHandler(
    "!",
    "maintenance",
    maintenance,
    filters.Chat(ADMIN_USER_CHAT_IDS) & ~filters.UpdateType.EDITED_MESSAGE,
)
maintenance_callback_handler = CallbackQueryHandler(maintenance, pattern="^MAINTENANCE")

stop_handler = PrefixHandler(
    "!",
    "stop",
    stop,
    filters.Chat(ADMIN_USER_CHAT_IDS) & ~filters.UpdateType.EDITED_MESSAGE,
)
stop_callback_handler = CallbackQueryHandler(stop, pattern="^STOP_BOT")

button_handler = CommandHandler("button", button, filters.Chat(ADMIN_USER_CHAT_IDS))

broadcast_handler = CommandHandler("broadcast", broadcast, filters.Chat(ADMIN_USER_CHAT_IDS))
broadcast_callback_handler = CallbackQueryHandler(broadcast_callback)

bot_update_handler = CommandHandler(
    "notify_bot_update", notify_bot_update, filters.Chat(ADMIN_USER_CHAT_IDS)
)

admin_handlers = {
    0: [
        admin_help_handler,
        maintenance_handler,
        maintenance_callback_handler,
        stop_handler,
        stop_callback_handler,
        button_handler,
        # broadcast_handler,
        # broadcast_callback_handler,
        bot_update_handler,
    ]
}
