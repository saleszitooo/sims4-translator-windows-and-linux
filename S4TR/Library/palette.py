# -*- coding: utf-8 -*-
"""
Paletas de cores da S4TR.Library — apenas o design Horizon SaaS
nos temas Branco (light) e Preto (dark).
"""

from dataclasses import dataclass, field
from typing import Dict


@dataclass(frozen=True)
class ChipColors:
    bg: str
    border: str
    fg: str


@dataclass
class Palette:
    """Valores visuais do tema Horizon SaaS (preto ou branco)."""

    name: str = 'light'
    layout: str = 'horizon'
    dark: bool = False

    window_bg: str = '#F4F5F8'
    surface: str = '#FFFFFF'
    surface_alt: str = '#FAFAFC'
    surface_border: str = '#E5E7EE'
    panel_radius: int = 18
    ctrl_radius: int = 10
    row_radius: int = 10
    toolbar_radius: int = 12

    text: str = '#141418'
    text_disabled: str = '#A3A7B5'
    muted: str = '#585C69'
    faint: str = '#8C91A1'
    input_bg: str = '#F1F3F7'
    plain_edit: str = '#FFFFFF'
    border: str = '#E2E5EE'
    border_light: str = 'rgba(0, 0, 0, 0.08)'
    border_dark: str = 'rgba(0, 0, 0, 0.14)'
    border_focus: str = '#141418'
    hover: str = '#F3F5F9'
    selected: str = '#18181D'
    selected_text: str = '#FFFFFF'
    nav_active_bg: str = '#ECEEF4'

    accent: str = '#18181D'
    accent_from: str = '#2B2B33'
    accent_to: str = '#111115'
    accent_text: str = '#FFFFFF'
    accent_soft: str = '#ECEEF3'

    cta_from: str = '#25262E'
    cta_to: str = '#111216'
    cta_text: str = '#FFFFFF'
    cta_sub: str = 'rgba(255, 255, 255, 0.78)'
    cta_btn_bg: str = '#FFFFFF'
    cta_btn_hover: str = '#F0F2F7'
    cta_btn_fg: str = '#141418'

    tool_bg: str = 'transparent'
    tool_bg_hover: str = '#ECEEF4'
    tool_border: str = '#E2E5EE'
    tool_fg: str = '#3C404B'

    warn_bg: str = '#FFF2D9'
    warn_fg: str = '#945700'
    warn_border: str = '#F5D89F'

    error_fg: str = '#D14343'
    success_fg: str = '#15803D'

    popup: str = '#FFFFFF'
    scrollbar: str = 'rgba(20, 20, 24, 0.22)'
    scrollbar_hover: str = 'rgba(20, 20, 24, 0.42)'
    progressbar_bg: str = '#E7E9F0'

    # Cores semânticas da tabela e da barra de progresso do Sims 4 Translator
    row_translated: str = '#FFFFFF'
    row_translated_odd: str = '#F3F4F7'
    bar_translated: str = '#FFFFFF'

    row_validated: str = '#CECEE7'
    row_validated_odd: str = '#C2C2E0'
    bar_validated: str = '#B5B5DC'

    row_progress: str = '#ECCDEC'
    row_progress_odd: str = '#E7C1E7'
    bar_progress: str = '#E2B4E2'

    row_unvalidated: str = '#F2C3C2'
    row_unvalidated_odd: str = '#EEB4B2'
    bar_unvalidated: str = '#EA9F9D'

    row_replaced: str = '#C7FFFF'
    row_replaced_odd: str = '#E6FFFF'

    row_different: str = '#EFD7C4'
    row_different_odd: str = '#EACCB5'

    # Cores do editor de texto
    editor_lines: str = '#ECEEF3'
    editor_lines_text: str = '#8C91A1'
    editor_lines_border: str = '#E2E5EE'
    editor_line: str = '#F4F5F8'
    editor_bracket: str = 'rgba(0, 0, 0, 0.12)'
    editor_simname: str = '#2B7A18'
    editor_simname_bold: bool = True
    editor_male: str = '#0057AD'
    editor_male_bold: bool = True
    editor_female: str = '#914C9C'
    editor_female_bold: bool = True
    editor_tag: str = '#6E7382'

    font_sans: str = "Roboto, 'Segoe UI', 'Noto Sans', 'DejaVu Sans', sans-serif"
    font_mono: str = "'JetBrains Mono', 'DejaVu Sans Mono', 'Liberation Mono', Consolas, monospace"

    chips: Dict[str, ChipColors] = field(default_factory=dict)

    def chip(self, kind: str) -> ChipColors:
        return self.chips.get(kind) or ChipColors(bg=self.input_bg, border=self.border, fg=self.text)

    @classmethod
    def white(cls) -> 'Palette':
        """Tema Branco (Horizon SaaS claro)."""
        return cls(
            name='light',
            dark=False,
            chips={
                'total': ChipColors(bg='#ECEEF4', border='transparent', fg='#141418'),
                'validated': ChipColors(bg='#E3E4F6', border='transparent', fg='#393B80'),
                'progress': ChipColors(bg='#F5E2F5', border='transparent', fg='#7A287A'),
                'unvalidated': ChipColors(bg='#FBE2E2', border='transparent', fg='#A12626'),
                'translated': ChipColors(bg='#E4F5EC', border='transparent', fg='#0F6B3E'),
                'warn': ChipColors(bg='#FFF2D9', border='#F5D89F', fg='#945700'),
                'neutral': ChipColors(bg='#ECEEF4', border='transparent', fg='#4A4E5A'),
            },
        )

    @classmethod
    def black(cls) -> 'Palette':
        """Tema Preto (Horizon SaaS escuro)."""
        return cls(
            name='dark',
            dark=True,
            window_bg='#0B0C0F',
            surface='#14151A',
            surface_alt='#191B21',
            surface_border='#24262F',
            text='#F4F4F6',
            text_disabled='#5A5E6B',
            muted='#A0A4B0',
            faint='#6E7382',
            input_bg='#1B1D24',
            plain_edit='#16181E',
            border='#282B36',
            border_light='rgba(255, 255, 255, 0.11)',
            border_dark='rgba(255, 255, 255, 0.16)',
            border_focus='#F4F4F6',
            hover='#1E2028',
            selected='#F2F2F5',
            selected_text='#111115',
            nav_active_bg='#232630',
            accent='#F2F2F5',
            accent_from='#F4F4F6',
            accent_to='#D4D6DE',
            accent_text='#111115',
            accent_soft='#22252F',
            cta_from='#23252E',
            cta_to='#17181E',
            cta_text='#F4F4F6',
            cta_sub='rgba(244, 244, 246, 0.72)',
            cta_btn_bg='#F4F4F6',
            cta_btn_hover='#FFFFFF',
            cta_btn_fg='#111115',
            tool_bg='#1B1D24',
            tool_bg_hover='#262934',
            tool_border='#2C303D',
            tool_fg='#D8DBE3',
            warn_bg='#2A2112',
            warn_fg='#F5C469',
            warn_border='#57421E',
            error_fg='#EC7272',
            success_fg='#67D294',
            popup='#181920',
            scrollbar='rgba(255, 255, 255, 0.20)',
            scrollbar_hover='rgba(255, 255, 255, 0.36)',
            progressbar_bg='#20222B',
            row_translated='#1A1B20',
            row_translated_odd='#21232A',
            bar_translated='#2A2C34',
            row_validated='#32324A',
            row_validated_odd='#3F3F5C',
            bar_validated='#8585C2',
            row_progress='#4E314E',
            row_progress_odd='#613D61',
            bar_progress='#CF84CF',
            row_unvalidated='#552827',
            row_unvalidated_odd='#6A3230',
            bar_unvalidated='#DE6A66',
            row_replaced='#214848',
            row_replaced_odd='#295858',
            row_different='#523B29',
            row_different_odd='#664933',
            editor_lines='#16181E',
            editor_lines_text='#7A7F8E',
            editor_lines_border='#282B36',
            editor_line='#1C1E26',
            editor_bracket='rgba(255, 255, 255, 0.16)',
            editor_simname='#73BD79',
            editor_simname_bold=False,
            editor_male='#70AEFF',
            editor_male_bold=False,
            editor_female='#CF84CF',
            editor_female_bold=False,
            editor_tag='#8B90A0',
            chips={
                'total': ChipColors(bg='#22252F', border='#2E3240', fg='#F4F4F6'),
                'validated': ChipColors(bg='#282842', border='#42426E', fg='#B8B8F0'),
                'progress': ChipColors(bg='#3D243D', border='#693E69', fg='#E6A8E6'),
                'unvalidated': ChipColors(bg='#422020', border='#733636', fg='#F29B9B'),
                'translated': ChipColors(bg='#1B3629', border='#2D5C45', fg='#8BE0B0'),
                'warn': ChipColors(bg='#2A2112', border='#57421E', fg='#F5C469'),
                'neutral': ChipColors(bg='#22252F', border='#2E3240', fg='#C2C6D2'),
            },
        )

    @classmethod
    def create(cls, name: str = 'light') -> 'Palette':
        if (name or '').lower() in ('dark', 'black', 'preto'):
            return cls.black()
        return cls.white()
