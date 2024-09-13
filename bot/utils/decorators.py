import asyncio
import logging
import random
from functools import wraps
from typing import Any, Callable, Coroutine, List, Optional

from telegram import LinkPreviewOptions, Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import ContextTypes

from utils.database import get_tutor
from utils.constants import SUPPORT_GROUP_USERNAME
from utils.shortcuts import username_link

logger = logging.getLogger(__name__)


def send_action(action: ChatAction, timeout: int = 5):
    """
    Decorator that sends a chat action to indicate ongoing processing while
    executing the decorated function.

    Args:
        action (`ChatAction`): The type of chat action to send.
        timeout (int): The timeout value for the task execution.

    Returns:
        Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]: The
            decorated function with the added chat action functionality.
    """

    def send_action_decorator(
        func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
    ) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
        @wraps(func)
        async def wrapper_send_action(
            update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs
        ):
            chat = update.effective_chat

            task = context.application.create_task(
                func(update, context, *args, **kwargs), update=update
            )
            try:
                while not task.done():
                    context.application.create_task(chat.send_action(action))
                    await asyncio.wait_for(asyncio.shield(task), timeout)
                return task.result()
            except (asyncio.TimeoutError, asyncio.InvalidStateError):
                pass  # Task took too long, but keep it running


        return wrapper_send_action

    return send_action_decorator


typing = send_action(ChatAction.TYPING)
"""Sends `typing` action while processing `func` callback."""

upload_document = send_action(ChatAction.UPLOAD_DOCUMENT)
"""Sends `upload_document` action while processing `func` callback."""


def registration_required(
    func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
    """
    Decorator that enforces user registration before allowing access to specific bot features.

    Args:
        func (Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]): The
            decorated function that requires user registration.

    Returns:
        Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]: The wrapped
            function with registration check and redirection logic.
    """

    @wraps(func)
    @typing
    async def wrapper_registration_required(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        chat = update.effective_chat

        registration_message = (
            "Hey there! It looks like you haven't registered yet. To access this feature, "
            "please complete your registration by using the /register command. This unlocks all "
            "the cool features like job notifications. \n\nNeed help? Join our support group "
            f"{username_link(SUPPORT_GROUP_USERNAME, "here")}."
        )

        # Check if the user is registered
        if not await get_tutor(user.id):
            await context.bot.send_message(
                chat_id=chat.id,
                text=registration_message,
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
            return None

        return await func(update, context)

    return wrapper_registration_required


def wait(
    text: Optional[str] = None,
    randomize: Optional[bool] = False,
    sleep: Optional[int] = None,
    random_texts: Optional[List[str]] = None,
):
    """
    Decorator that displays a temporary wait message before executing the decorated function.

    Args:
        text (str, optional): Message to display during the wait.
        randomize (bool, optional): If True, randomly chooses a message from `random_texts`.
        sleep (int, optional): Number of seconds to pause execution before calling the decorated
            function.
        random_texts (List[str], optional): List of messages to choose from if `text` is not
            provided and `randomize` is True.

    Returns:
        Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]: The decorated
                function with the added wait message functionality.
    """

    if random_texts is None:
        random_texts = ["Please wait...", "Wait a minute...", "Just a sec..."]

    def wait_decorator(
        func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
    ) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
        @wraps(func)
        async def wrapper_wait(
            update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs
        ):
            chat = update.effective_chat

            # Choose wait message
            if randomize:
                wait_message_text = random.choice(random_texts)
            else:
                if not isinstance(text, str):
                    raise ValueError("`text` must be a string if `randomize` is False.")
                wait_message_text = text

            # Create a task to send the wait message
            wait_message_task = context.application.create_task(
                context.bot.send_message(
                    chat.id, text=wait_message_text, parse_mode=ParseMode.HTML
                ),
                update=update,
            )

            # Do a sleep if specified
            if sleep:
                await asyncio.sleep(sleep)

            # Execute the decorated function concurrently
            result = await asyncio.gather(
                func(update, context, *args, **kwargs), wait_message_task
            )

            # Delete the wait message after the decorated function completes
            try:
                await wait_message_task.result().delete()
            except Exception as exc:  # pylint: disable=broad-exception-caught
                logger.debug("Failed to delete wait message: %s", exc)

            return result[0]

        return wrapper_wait

    return wait_decorator

