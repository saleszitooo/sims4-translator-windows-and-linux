# -*- coding: utf-8 -*-
"""Tema Preto (Horizon SaaS escuro) derivado da S4TR.Library."""

from S4TR.Library.palette import Palette

_P = Palette.black()

WINDOW = _P.window_bg

TEXT = _P.text
TEXT_DISABLED = _P.text_disabled
TEXT_MUTED = _P.muted
TEXT_ERROR = _P.error_fg

BORDER_LIGHT = _P.border_light
BORDER_DARK = _P.border_dark
BORDER_FOCUS = _P.border_focus

LINE_EDIT = _P.input_bg
PLAIN_EDIT = _P.plain_edit
COMBOBOX = _P.input_bg

BUTTON = _P.surface
BUTTON_HOVER = _P.tool_bg_hover
BUTTON_PRESSED = _P.hover
BUTTON_DISABLED = _P.input_bg
BUTTON_DEFAULT = _P.accent
BUTTON_DEFAULT_HOVER = _P.accent_from
BUTTON_DEFAULT_TEXT = _P.accent_text

SCROLLBAR = _P.scrollbar
SCROLLBAR_HOVER = _P.scrollbar_hover

SELECTION = _P.selected
SELECTION_TEXT = _P.selected_text

TAB_INACTIVE = _P.input_bg
TAB_ACTIVE = _P.surface
TAB_ACTIVE_BORDER = _P.accent

TRANSLATED_TABLEVIEW = _P.row_translated
TRANSLATED_TABLEVIEW_ODD = _P.row_translated_odd
TRANSLATED_BAR = _P.bar_translated

VALIDATED_TABLEVIEW = _P.row_validated
VALIDATED_TABLEVIEW_ODD = _P.row_validated_odd
VALIDATED_BAR = _P.bar_validated

PROGRESS_TABLEVIEW = _P.row_progress
PROGRESS_TABLEVIEW_ODD = _P.row_progress_odd
PROGRESS_BAR = _P.bar_progress

UNVALIDATED_TABLEVIEW = _P.row_unvalidated
UNVALIDATED_TABLEVIEW_ODD = _P.row_unvalidated_odd
UNVALIDATED_BAR = _P.bar_unvalidated

DIFFERENT_TABLEVIEW = _P.row_different
DIFFERENT_TABLEVIEW_ODD = _P.row_different_odd

PROGRESSBAR = _P.progressbar_bg

EDITOR_LINES = _P.editor_lines
EDITOR_LINES_TEXT = _P.editor_lines_text
EDITOR_LINES_BORDER = _P.editor_lines_border

EDITOR_LINE = _P.editor_line
EDITOR_BRACKET = _P.editor_bracket

EDITOR_SIMNAME = _P.editor_simname
EDITOR_SIMNAME_BOLD = _P.editor_simname_bold

EDITOR_MALE = _P.editor_male
EDITOR_MALE_BOLD = _P.editor_male_bold

EDITOR_FEMALE = _P.editor_female
EDITOR_FEMALE_BOLD = _P.editor_female_bold

EDITOR_VAR_BOLD = True

EDITOR_TAG = _P.editor_tag

HEADER = _P.surface_alt

FONT_SANS = _P.font_sans
FONT_MONOSPACE = _P.font_mono
