import asyncio
import random
from functools import wraps
from typing import Any, List, Callable, Coroutine, Optional, Union

from telegram import Update, LinkPreviewOptions
from telegram.ext import ContextTypes
from telegram.constants import ChatAction, ParseMode

from components.utils.constants import SUPPORT_GROUP_USERNAME
from components.core.functions.database import get_tutor


def send_action(action: ChatAction):
    """
    Decorator that sends a chat action to indicate ongoing processing before 
    executing the decorated function.

    Args:
        action (`ChatAction`): The type of chat action to send.

    Returns:
        Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]: The decorated
            function with the added chat action functionality.
    """
    def send_action_decorator(
        func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
    ) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
        @wraps(func)
        async def wrapper_send_action(
            update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs
        ):
            chat = update.effective_chat

            await chat.send_action(action)

            return await func(update, context, *args, **kwargs)

        return wrapper_send_action
    return send_action_decorator

typing = send_action(ChatAction.TYPING)
"""Send `typing` action while processing `func` callback."""

def registration_required(
    func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
    """
    Decorator that enforces user registration before accessing specific features or services within the bot.
    
    Args:
        func (Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]):
            The decorated function that requires user registration.

    Returns:
        Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]: The wrapped
        function with registration check and redirection logic.
    """
    @wraps(func)
    @typing
    async def wrapper_registration_required(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        chat = update.effective_chat
        
        text = (
            "It seems like you haven't registered as a "
            "tutor yet. To access certain features and services, please "
            "start by registering with us. You can do this by using the "
            "/register command. Once registered, you'll have full access "
            f"to our services.\n\n"
            f'<b><a href="https://t.me/{SUPPORT_GROUP_USERNAME}">Let us know</a></b> '
            "if you need any assistance along the way!"
        )
        
        if not (await get_tutor(user.id)):
            await context.bot.send_message(
                chat_id=chat.id,
                text=text,
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
            return None
        
        return await func(update, context)
    return wrapper_registration_required

def wait(
    text: Optional[Union[str, List[str]]] = None,
    randomize: Optional[bool] = False,
    sleep: Optional[int] = None,
    random_texts: Optional[List[str]] = ["Please wait...", "Wait a minute...", "Just a sec..."],
):
    """
    Decorator displaying a temporary wait message before executing the decorated function.

    Args:
        text (str | List[str], optional): Message or list of messages to display during the wait.
            - If `randomize` is True, a random message is chosen from the list (or `random_texts` if not provided).
            - If `randomize` is False, a single string message is displayed.
        randomize (bool, optional): If True, randomly chooses a message from `text` (must be a list).
                                    Defaults to False.
        sleep (int, optional): Number of seconds to pause execution before calling the decorated function.
                                Defaults to None.
        random_texts (List[str], optional): Default list of messages to choose from if `text` is not provided 
                                            and `randomize` is True. Defaults to ["Please wait...", "Wait a minute...", "Just a sec..."].

    Returns:
        Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]: The decorated
                function with the added wait message functionality.
    """

    def wait_decorator(
        func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
    ) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
        @wraps(func)
        async def wrapper_wait(
            update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs
        ):
            chat = update.effective_chat

            # Validate and choose wait message
            if randomize:
                if text:
                    if not isinstance(text, list):
                        raise ValueError("`text` must be a list if `randomize` is True.")
                    wait_message_text = random.choice(text)
                else:
                    wait_message_text = random.choice(random_texts)
            else:
                if not isinstance(text, str):
                    raise ValueError("`text` must be a string if `randomize` is False.")
                wait_message_text = text

            # Send wait message and sleep (if needed)
            wait_message = await context.bot.send_message(
                chat.id, text=wait_message_text, parse_mode=ParseMode.HTML
            )
            if sleep:
                await asyncio.sleep(sleep)

            # Execute the decorated function and delete wait message after
            await wait_message.delete()

            return await func(update, context, *args, **kwargs)

        return wrapper_wait
    return wait_decorator
