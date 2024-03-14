import asyncio
import random
from functools import wraps
from typing import Any, List, Callable, Coroutine, Optional, Union

from telegram import Update, LinkPreviewOptions
from telegram.ext import ContextTypes
from telegram.constants import ChatAction, ParseMode

from components.utils.constants import SUPPORT_GROUP_CHAT_ID
from components.core.functions.dbfunctions import get_tutor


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
        async def wrapper_send_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id,
                action=action,
            )
            return await func(update, context)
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
        support_group_chat = await context.bot.get_chat(SUPPORT_GROUP_CHAT_ID)
        
        text = (
            "Hey there! It seems like you haven't registered as a "
            "tutor yet. To access certain features and services, please "
            "start by registering with us. You can do this by using the "
            "/register command. Once registered, you'll have full access "
            f'to our services. <b><a href="{support_group_chat.link}">Let us know</a></b> '
            "if you need any assistance along the way!"
        )
        
        # Temporarily commenting out the line below until bot persistence is implemented
        # if not context.user_data.get("is_registered"):
        if not (await get_tutor(update.effective_user.id)):
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=text,
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
            return None
        return await func(update, context)
    return wrapper_registration_required

def wait(
    msg: Optional[Union[str, List[str]]] = None,
    randomize: Optional[bool] = False,
    sleep: Optional[int] = None,
):
    """
    Decorator displaying a temporary wait message before executing the decorated function.
    
    Args:
        msg (`str` | List[`str`], optional): Message or list of messages to display during the wait.
        randomize (`bool`, optional): If True, randomly chooses whether to display the message (50% chance).
        sleep (`int`, optional): Number of seconds to pause execution before calling the decorated function.
        
    Returns:
        Callable[[`Update`, `ContextTypes.DEFAULT_TYPE`], Coroutine[Any, Any, None]]: The decorated
            function with the added wait message functionality.
    """
    def wait_decorator(
        func: Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]
    ) -> Callable[[Update, ContextTypes.DEFAULT_TYPE], Coroutine[Any, Any, None]]:
        @wraps(func)
        async def wrapper_wait(update: Update, context: ContextTypes.DEFAULT_TYPE):
            wait_messages = [
                    "Please wait...",
                    "Wait a minute...",
                    "Just a moment...",
                    "Just a sec...",
                    "I'm working on it...",
                    "Your patience is appreciated...",
                ]
            
            if randomize:
                if msg is not None:
                    raise ValueError("`msg` must be `None` if `radomize` is set to `True`.")
                
                wait_msg = random.choice(wait_messages)
                wait_message = await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=wait_msg,
                )
                if sleep:
                    asyncio.sleep(sleep)
                        
            else:
                wait_msg = msg if msg else wait_messages[0]
                wait_message = await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text=wait_msg,
                )
                if sleep:
                    asyncio.sleep(sleep)
                
            value = await func(update, context)
            await wait_message.delete()
            return value
        return wrapper_wait
    return wait_decorator