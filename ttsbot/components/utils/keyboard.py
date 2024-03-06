from typing import Union, List, Dict

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def arrange_menu(
    buttons: List[InlineKeyboardButton],
    n_cols: int,
    header_buttons: Union[InlineKeyboardButton, List[InlineKeyboardButton]] = None,
    footer_buttons: Union[InlineKeyboardButton, List[InlineKeyboardButton]] = None,
) -> List[List[InlineKeyboardButton]]:
    menu = [buttons[i: i + n_cols] for i in range(0, len(buttons), n_cols)]

    if header_buttons:
        menu.insert(0, header_buttons if isinstance(header_buttons, list) else [header_buttons])
    if footer_buttons:
        menu.append(footer_buttons if isinstance(header_buttons, list) else [footer_buttons])

    return menu

def build_checkbox_menu(
    cbd_state: Dict[str, bool],
    cbd_text: Dict[str, str],
    cbd_prefix: str,
    checkbox_emoji: str = "✅",
    header_buttons: Union[InlineKeyboardButton, List[InlineKeyboardButton]] = None,
    footer_buttons: Union[InlineKeyboardButton, List[InlineKeyboardButton]] = None,
) -> InlineKeyboardMarkup:
    menu = [
        [
            InlineKeyboardButton(
                text=checkbox_emoji + " " + cbd_text[data] if cbd_state[data] else cbd_text[data],
                callback_data=cbd_prefix + " " + data,
                ),
        ]
        for data in cbd_text
    ]
    
    if header_buttons:
        menu.insert(0, header_buttons if isinstance(header_buttons, list) else [header_buttons])
    if footer_buttons:
        menu.append(footer_buttons if isinstance(header_buttons, list) else [footer_buttons])

    return InlineKeyboardMarkup(menu)