from typing import Union, List, Dict, Optional

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def arrange_menu(
    buttons: List[InlineKeyboardButton],
    n_cols: int,
    header_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
    footer_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
) -> List[List[InlineKeyboardButton]]:
    """
    Arrange a list of `InlineKeyboardButton` objects into a well-formatted multi-column menu
    with optional header and footer sections for enhanced user experience.

    Args:
        buttons (List[`InlineKeyboardButton`]): A list of `InlineKeyboardButton` objects representing
            the main menu items.
        n_cols (`int`): The desired number of columns for the main menu layout. Must be greater than zero.
        header_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional): 
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a header row 
            above the main menu. Defaults to `None` (no header).
        footer_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a footer row
            below the main menu. Defaults to `None` (no footer).

    Returns:
        List[List[`InlineKeyboardButton`]]: A list of lists, where each inner list represents a row
            of buttons in the arranged menu.
    """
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
    checkbox_emoji: Optional[str] = "✅",
    header_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
    footer_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
) -> InlineKeyboardMarkup:
    """
    Construct an `InlineKeyboardMarkup` object with checkbox-style buttons reflecting
    the current state (checked/unchecked) based on a provided dictionary.

    Args:
        cbd_state (Dict[`str`, `bool`]): A dictionary mapping data keys to their corresponding checkbox states.
        cbd_text (Dict[`str`, `str`]): A dictionary mapping data keys to the text displayed for each checkbox button.
        cbd_prefix (`str`): A prefix to prepend to callback data for each button.
        checkbox_emoji (`str`, optional): The emoji to be used for checkboxes (defaults to "✅").
        header_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a header row above the menu.
            Defaults to `None` (no header).
        footer_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a footer row below the menu.
            Defaults to `None` (no footer).
    
    Returns:
        `InlineKeyboardMarkup`: An `InlineKeyboardMarkup` object containing the constructed checkbox menu.
    """
    assert len(cbd_state) == len(cbd_text), "`cbd_state` and `cbd_text` must have the same length"
    
    menu = [
        [
            InlineKeyboardButton(
                text=checkbox_emoji + " " + cbd_text[cbd] if cbd_state[cbd] else cbd_text[cbd],
                callback_data=cbd_prefix + " " + cbd,
            ),
        ]
        for cbd in cbd_text
    ]
    
    if header_buttons:
        if isinstance(header_buttons, list):
            for header_button in reversed(header_buttons):
                menu.insert(0, header_button)
        else:
            menu.insert(0, [header_buttons])
    if footer_buttons:
        if isinstance(header_buttons, list):
            for footer_button in footer_buttons:
                menu.append(footer_button)
        else:
            menu.append([footer_buttons])

    return InlineKeyboardMarkup(menu)