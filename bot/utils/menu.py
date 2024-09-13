from typing import Dict, List, Optional, Union

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def arrange_menu(
    buttons: List[InlineKeyboardButton],
    n_cols: int,
    header_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
    footer_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
) -> List[List[InlineKeyboardButton]]:
    """
    Arranges a list of `InlineKeyboardButton` objects into a well-formatted multi-column menu
    with optional header and footer sections for enhanced user experience.

    Args:
        buttons (List[`InlineKeyboardButton`]): A list of `InlineKeyboardButton` objects
            representing the main menu items.
        n_cols (`int`): The desired number of columns for the main menu layout. Must be greater
            than zero.
        header_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a header row
            above the main menu.
        footer_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a footer row
            below the main menu.

    Returns:
        List[List[`InlineKeyboardButton`]]: A list of lists, where each inner list represents a
            row of buttons in the arranged menu.
    """
    menu = [buttons[i : i + n_cols] for i in range(0, len(buttons), n_cols)]
    if header_buttons:
        menu.insert(0, header_buttons if isinstance(header_buttons, list) else [header_buttons])
    if footer_buttons:
        menu.append(footer_buttons if isinstance(header_buttons, list) else [footer_buttons])

    return menu


def build_checkbox_menu(  # pylint: disable=too-many-arguments
    cbd_state: Dict[str, bool],
    cbd_text: Dict[str, str],
    cbd_prefix: str,
    checkbox_emoji: Optional[str] = "✅",
    header_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
    footer_buttons: Optional[Union[InlineKeyboardButton, List[InlineKeyboardButton]]] = None,
    buttons_per_row: Optional[int] = 2,
) -> InlineKeyboardMarkup:
    """
    Constructs an `InlineKeyboardMarkup` object with checkbox-style buttons reflecting
    the current state (checked/unchecked) based on a provided dictionary.

    Args:
        cbd_state (Dict[`str`, `bool`]): A dictionary mapping data keys to their corresponding
            checkbox states.
        cbd_text (Dict[`str`, `str`]): A dictionary mapping data keys to the text displayed for
            each checkbox button.
        cbd_prefix (`str`): A prefix to prepend to callback data for each button.
        checkbox_emoji (`str`, optional): The emoji to be used for checkboxes.
        header_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a header row
            above the menu.
        footer_buttons (`InlineKeyboardButton` | List[`InlineKeyboardButton`], optional):
            A single `InlineKeyboardButton` or a list of buttons to be displayed as a footer row
            below the menu.
        buttons_per_row (`int`, optional): The desired number of buttons per row in the menu. This
            argument affects the arrangement of both `header_buttons` and `footer_buttons`.

    Returns:
        `InlineKeyboardMarkup`: The constructed checkbox menu.
    """
    assert len(cbd_state) == len(cbd_text), "`cbd_state` and `cbd_text` must have the same length"

    # Build checkbox buttons based on state and text dictionaries
    menu = [
        [
            InlineKeyboardButton(
                text=f"{checkbox_emoji} {cbd_text[cbd]}" if cbd_state[cbd] else cbd_text[cbd],
                callback_data=f"{cbd_prefix} {cbd}",
            ),
        ]
        for cbd in cbd_text
    ]

    # Arrange header buttons (if provided)
    if header_buttons:
        if isinstance(header_buttons, list):
            for i in range(0, len(header_buttons), buttons_per_row):
                row = header_buttons[i : i + buttons_per_row]
                menu.insert(0, row)
        else:
            menu.insert(0, [header_buttons])

    # Arrange footer buttons (if provided)
    if footer_buttons:
        if isinstance(footer_buttons, list):
            for i in range(0, len(footer_buttons), buttons_per_row):
                row = footer_buttons[i : i + buttons_per_row]
                menu.append(row)
        else:
            menu.append([footer_buttons])

    return InlineKeyboardMarkup(menu)
