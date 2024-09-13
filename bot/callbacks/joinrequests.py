import datetime
from typing import Tuple, Union, cast

from ptb_pagination import InlineKeyboardPaginator
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    Message,
    Update,
    User,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden
from telegram.ext import CallbackQueryHandler, ChatJoinRequestHandler, ContextTypes
from telegram.helpers import mention_html

from utils.constants import (
    ERROR_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_CHAT_ID,
    SUPPORT_GROUP_RULES,
    SUPPORT_GROUP_USERNAME,
)

REQUEST_TIMEOUT = 2  # in hours


async def approve_user(
    user: Union[int, User], chat_id: int, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Approves a user's join request to a chat."""
    try:
        if isinstance(user, User):
            await user.approve_join_request(chat_id=chat_id)
        else:
            await context.bot.approve_chat_join_request(chat_id=chat_id, user_id=user)
    except BadRequest as exc:
        user_mention = f"{user.username} - {user.id}" if isinstance(user, User) else str(user)
        error_message = f"{exc} - {user_mention}"
        raise BadRequest(error_message) from exc
    except Forbidden as exc:
        if "user is deactivated" not in exc.message:
            raise exc


async def decline_user(
    user: Union[int, User], chat_id: int, context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Declines a user's join request to a chat."""
    try:
        if isinstance(user, User):
            await user.decline_join_request(chat_id=chat_id)
        else:
            await context.bot.decline_chat_join_request(chat_id=chat_id, user_id=user)
    except BadRequest as exc:
        user_mention = f"{user.username} - {user.id}" if isinstance(user, User) else str(user)
        error_message = f"{exc} - {user_mention}"
        raise BadRequest(error_message) from exc
    except Forbidden as exc:
        if "user is deactivated" not in exc.message:
            raise exc


async def join_request(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles a user's request to join a chat."""
    request = update.chat_join_request
    user = request.from_user
    user_chat_id = request.user_chat_id
    group_chat_id = request.chat.id

    # Check for existing join request timeout job
    jobs = context.job_queue.get_jobs_by_name(f"JOIN_TIMEOUT {group_chat_id} {user.id}")
    if jobs:
        # Skip sending message if a job already exists
        return

    text = (
        f"Hi, <b>{user.mention_html()}</b>! I'm <b>{context.bot.bot.mention_html()}</b>, "
        f"the guardian of the <b>{mention_html(JOB_POST_CHANNEL_CHAT_ID, "tts")}</b> "
        "support group that you requested to join.\n\nBefore joining the group, take a "
        "moment to read through the following group rules attentively.\n\nℹ️ In case I miss "
        f"your confirmation within {REQUEST_TIMEOUT} hours, feel free to reach out to one of the "
        "group admins. 😊"
    )

    reply_markup = InlineKeyboardMarkup.from_button(
        InlineKeyboardButton("Read the rules", callback_data=f"join#1#{group_chat_id}")
    )
    try:
        message = await context.bot.send_message(
            user_chat_id, text=text, parse_mode=ParseMode.HTML, reply_markup=reply_markup
        )
    except Forbidden:
        # Handle user blocking the bot
        text = (
            f"User {user.mention_html()} with id {user.id} requested to join the group "
            f"{request.chat.username} but has blocked me. Please manually handle this."
        )
        await context.bot.send_message(chat_id=ERROR_CHANNEL_CHAT_ID, text=text)
        return

    # Schedule join request timeout job
    context.job_queue.run_once(
        callback=join_request_timeout_job,
        when=datetime.timedelta(hours=REQUEST_TIMEOUT),
        data=(user, message),
        name=f"JOIN_TIMEOUT {group_chat_id} {user.id}",
        user_id=user.id,
        chat_id=group_chat_id,
    )


async def pagination_callback(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles a callback query related to navigating the group rules."""
    query = update.callback_query

    await query.answer()
    try:
        _, current_page, group_chat_id = query.data.split("#")
    except ValueError:
        # Handle case where there are less than 3 parts
        _, current_page = query.data.split("#")
    current_page = int(current_page)

    paginator = InlineKeyboardPaginator(len(SUPPORT_GROUP_RULES), current_page, "join#{page}")
    if current_page == paginator.page_count:
        footer_buttons = [
            InlineKeyboardButton(
                "I have read the rules 📖", callback_data=f"JOIN 1 {group_chat_id}"
            ),
            InlineKeyboardButton("Cancel", callback_data="DELETE_ONCLICK"),
        ]
        for button in footer_buttons:
            paginator.add_after(button)

    await query.edit_message_text(
        text=SUPPORT_GROUP_RULES[current_page - 1],
        parse_mode=ParseMode.HTML,
        reply_markup=paginator.markup,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def join_request_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles a callback query related to confirming the user has read the group rules."""
    query = update.callback_query
    user = update.effective_user

    _, press, group_chat_id = query.data.split()
    if press == "2":
        jobs = context.job_queue.get_jobs_by_name(f"JOIN_TIMEOUT {group_chat_id} {user.id}")
        if jobs:
            for job in jobs:
                job.schedule_removal()

        try:
            await approve_user(user, int(group_chat_id), context)
        except BadRequest as exc:
            # If the user was already approved for some reason, we can just ignore the error
            if "User_already_participant" not in exc.message:
                raise exc
    else:
        text = (
            "Affirm that you have read the rules by double-tapping "
            "the button at the bottom of the message."
        )
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton(
                text="Tap again to confirm",
                callback_data=f"JOIN 2 {group_chat_id}",
            )
        )
        try:
            await query.edit_message_text(text, reply_markup=reply_markup)
        except BadRequest as exc:
            # Ignore clicks too fast, but raise other exceptions
            if "Message is not modified" not in exc.message:
                raise exc


async def join_request_timeout_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Automatically declines a user's join request if they don't confirm within `REQUEST_TIMEOUT`
    hours.
    """
    job = context.job
    chat_id = job.chat_id
    user, message = cast(Tuple[User, Message], job.data)

    await decline_user(user, chat_id, context)

    try:
        text = (
            f"Your request to join the <b>{mention_html(JOB_POST_CHANNEL_CHAT_ID, "tts")}</b> "
            "support group has timed out. Please send a new request to join."
        )
        await message.edit_text(text, parse_mode=ParseMode.HTML)
    except Forbidden as exc:
        if "user is deactivated" not in exc.message:
            raise exc
    except BadRequest as exc:
        # These apparently happen frequently, e.g. when user clears the chat
        if exc.message not in [
            "Message to edit not found",
            "Can't access the chat",
            "Chat not found",
        ]:
            raise exc


join_request_handlers = [
    ChatJoinRequestHandler(join_request, username=SUPPORT_GROUP_USERNAME, block=False),
    CallbackQueryHandler(join_request_callback, pattern="^JOIN"),
    CallbackQueryHandler(pagination_callback, pattern="^join#[0-9]"),
]
