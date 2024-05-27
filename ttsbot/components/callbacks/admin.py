import asyncio
from typing import Any, Dict, Tuple, cast

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes, PrefixHandler, filters

from components.core.functions.database import get_all_tutors
from components.core.functions.decorators import typing, wait
from components.modules.notification_channels import notify_via_telegram
from components.utils.constants import ADMIN_USER_CHAT_IDS
from components.utils.keyboard import arrange_menu
from components.utils.util import format_field_name, format_tutor_data, load_tutor


@typing
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message with available admin commands and help information."""
    message = update.message

    commands_section = "\n".join(
        f"• <code>/{command}</code> - {description}"
        for command, description in [
            ("button", "Create messages with inline buttons."),
            ("broadcast", "Broadcast a message to all users."),
            ("tutorprofile", "View a tutor's profile by username or ID."),
            ("admin", "Access assistance on managing the bot."),
        ]
    )

    special_commands_section = "\n".join(
        f"• <code>!{command}</code> - {description}"
        for command, description in [
            ("maintenance", "Toggle the bot's maintenance mode."),
            ("stop", "Turn off the bot."),
            ("restart", "Restart the bot."),
        ]
    )

    admin_help_message = (
        f"<b>{context.bot.first_name} Control Center</b>\n\n"
        "<b>Commands</b>\n"
        f"{commands_section}\n\n"
        "<b>Special Commands</b>\n"
        f"{special_commands_section}"
    )
    await message.reply_html(admin_help_message)


@typing
async def maintenance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle maintenance mode functionality for the bot."""
    message = update.message
    args = context.args
    maintenance_mode = context.bot_data.get("bot_under_maintenance", False)

    # Handle case with no arguments (show current status)
    if not args:
        await message.reply_html(
            "Maintenance mode is currently "
            f"<b>{"enabled" if maintenance_mode else "disabled"}</b>."
        )
        return

    # Handle enabling maintenance mode
    if args[0] == "on":
        if not maintenance_mode:
            context.bot_data["bot_under_maintenance"] = True
            await message.reply_html("✅ Maintenance mode is now <b>enabled</b>.")
        else:
            await message.reply_text("The bot is already in maintenance mode.")
            
    # Handle disabling maintenance mode
    elif args[0] == "off":
        if maintenance_mode:
            context.bot_data["bot_under_maintenance"] = False
            await message.reply_html("✅ Maintenance mode is now <b>disabled</b>.")
        else:
            await message.reply_text("The bot is currently not in maintenance mode.")
    
    # Handle invalid arguments
    else:
        await message.reply_text(
            "Invalid command. Use `!maintenance on` or "
            "`!maintenance off` to manage maintenance mode."
        )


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
                InlineKeyboardButton("Yes", callback_data="STOP yes 1"),
                InlineKeyboardButton("No", callback_data="STOP no _"),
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
                    InlineKeyboardButton("⚠️ Tap again to confirm", callback_data="STOP yes 2")
                )
                try:
                    await query.edit_message_reply_markup(reply_markup=reply_markup)
                except BadRequest as exc:
                    # Ignore clicks too fast, but raise other exceptions
                    if "Message is not modified" not in exc.message:
                        raise exc
        else:
            await query.delete_message()


@wait(randomize=True, sleep=3)
@typing
async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Restart the bot by stopping the current application and potentially triggering
    a restart script. This function assumes a separate script or mechanism is
    responsible for restarting the bot process after stopping the current application.
    """
    chat = update.effective_chat

    await context.bot.send_message(
        chat.id, text="<strong>Restarting...</strong>", parse_mode=ParseMode.HTML
    )

    context.bot_data["restart"] = True
    context.application.stop_running()


@typing
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Allow admins to create messages with inline buttons attached to a replied message."""
    message = update.message
    replied_message = message.reply_to_message
    button_args = context.args

    # Validate usage: replied message and arguments required
    if not button_args or not replied_message:
        usage_message = (
            "Please use the command by replying to a message where you "
            "want to attach buttons.\n\n"
            "<b>Usage</b>:\n"
            "<code>/button --btn=[&lt;button_text&gt;, &lt;button_url_or_onclick&gt;] | "
            "--btn=[&lt;button_text2&gt;, &lt;button_url_or_onclick2&gt;] ...</code>\n\n"
            "• <code>button_text</code>: Text displayed on the button.\n"
            "• <code>button_url_or_onclick</code>: URL the button links to (optional) or "
            "callback action (optional).\n\n"
            "<b>Note</b>: You can only specify one of URL or callback action per button."
        )
        await message.reply_html(usage_message)
        return

    # Handle arguments with potential special character replacement (long dash)
    button_args = [arg.replace("—", "--") for arg in button_args]

    # Valid onclick actions
    onclick_actions = ["DELETE_ONCLICK"]

    # Extract button information from arguments
    buttons_info = []
    button_args = " ".join(button_args).split(" | ")
    for arg in button_args:
        if arg.startswith("--btn="):
            try:
                text, action = arg.split("=")[1].strip("[]").split(", ")
            except ValueError:
                # Handle invalid button format
                await message.reply_text(
                    "Invalid button format. Please provide comma-separated text and url/onclick."
                )
                return

            if any(action.startswith(prefix) for prefix in ["http", "www"]):
                url, onclick = action, None  # URL provided, no onclick
            else:
                url, onclick = None, action  # No URL, onclick action provided

            # Validate onclick action if provided
            if onclick and onclick not in onclick_actions:
                onclick_actions = [f"<code>{action}</code>" for action in onclick_actions]
                text = (
                    f"Invalid onclick action: <i>{onclick}</i>.\n\n"
                    f"<b>Valid actions</b>: {', '.join(onclick_actions)}"
                )
                await message.reply_html(text)
                return

            buttons_info.append((text, url, onclick))

    # Handle errors or empty buttons list
    if not buttons_info:
        await message.reply_text("No valid buttons found. Please check your arguments.")
        return

    # Create inline buttons from extracted information and arrange them
    buttons = [
        InlineKeyboardButton(text, url=url, callback_data=onclick)
        for text, url, onclick in buttons_info
    ]
    menu = arrange_menu(buttons, 2)

    try:
        # Reply with the original message and attached buttons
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

    except BadRequest as exc:
        # Handle potential "wrong http url" exception
        if "wrong http url" in exc.message:
            error_message = (
                "An invalid URL was provided for a button. Please ensure the URL "
                "starts with 'http', 'https', or 'www' and is a valid website address."
            )
            await message.reply_text(error_message)
        else:
            await message.reply_text(f"An error occurred: {exc}")


@wait("Loading tutor profile...", sleep=2)
@typing
async def tutor_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Provide a tutor's profile information to admins."""
    message = update.message
    args = context.args

    if not args or len(args) > 1:
        await message.reply_html(
            "<b>Usage</b>:\n<code>/tutorprofile</code> &lt;username or tutor_id&gt;"
        )
        return

    value = int(args[0]) if args[0].isdigit() else args[0]
    field = "username" if isinstance(value, str) else "tutor_id"
    tutor = await load_tutor(value, field)
    if not tutor:
        await message.reply_text(
            f"Couldn't find a profile for the given {format_field_name(field)}.",
            do_quote=message.build_reply_arguments(value),
        )
        return

    full_name = tutor.pop("full_name")
    profile_message = format_tutor_data(tutor)
    await message.reply_html(f"<b>Tutor Profile: {full_name}</b>\n\n{profile_message}")


@typing
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the `/broadcast` command for sending messages to tutors."""
    message = update.message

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

    # Parse broadcast configuration, ensuring arguments start with two hyphens (--)
    if broadcast_args:
        broadcast_args = [arg.replace("—", "--") for arg in broadcast_args]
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


def is_broadcast_query(callback_data: Any) -> bool:
    """
    Check if the callback data is in the expected format for buttons
    used in the broadcast functionality.
    """
    try:
        _, _, button_type = callback_data
        return button_type == "BROADCAST yes" or button_type == "BROADCAST no"
    except (ValueError, TypeError):
        return False


admin_help_handler = CommandHandler("admin", admin, filters.Chat(ADMIN_USER_CHAT_IDS))

maintenance_handler = PrefixHandler(
    "!",
    "maintenance",
    maintenance,
    filters.Chat(ADMIN_USER_CHAT_IDS) & ~filters.UpdateType.EDITED_MESSAGE,
)

stop_handler = PrefixHandler(
    "!",
    "stop",
    stop,
    filters.Chat(ADMIN_USER_CHAT_IDS) & ~filters.UpdateType.EDITED_MESSAGE,
)
stop_callback_handler = CallbackQueryHandler(stop, pattern="^STOP")

restart_handler = PrefixHandler(
    "!",
    "restart",
    restart,
    filters.Chat(ADMIN_USER_CHAT_IDS) & ~filters.UpdateType.EDITED_MESSAGE,
)

button_handler = CommandHandler("button", button, filters.Chat(ADMIN_USER_CHAT_IDS))

tutor_profile_handler = CommandHandler(
    "tutorprofile", tutor_profile, filters.Chat(ADMIN_USER_CHAT_IDS)
)

broadcast_handler = CommandHandler("broadcast", broadcast, filters.Chat(ADMIN_USER_CHAT_IDS))
broadcast_callback_handler = CallbackQueryHandler(broadcast_callback, pattern=is_broadcast_query)

admin_handlers = {
    0: [
        admin_help_handler,
        maintenance_handler,
        stop_handler,
        stop_callback_handler,
        restart_handler,
        button_handler,
        tutor_profile_handler,
        broadcast_handler,
        broadcast_callback_handler,
    ],
}
