# -*- coding: utf-8 -*-

from PySide6.QtCore import QMetaObject, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


class Ui_OptionsDialog(object):

    def setupUi(self, OptionsDialog):
        OptionsDialog.resize(580, 540)
        OptionsDialog.setMinimumSize(560, 520)

        layout = QVBoxLayout(OptionsDialog)

        self.tab_general = QWidget()
        self.tab_dictionaries = QWidget()
        self.tab_translators = QWidget()

        self.tabs = QTabWidget(OptionsDialog)
        self.tabs.addTab(self.tab_general, '')
        self.tabs.addTab(self.tab_dictionaries, '')
        self.tabs.addTab(self.tab_translators, '')

        layout.addWidget(self.tabs)

        self.build_general_tab()
        self.build_dictionaries_tab()
        self.build_translators_tab()

        QMetaObject.connectSlotsByName(OptionsDialog)

    def build_general_tab(self):
        vlayout = QVBoxLayout(self.tab_general)

        self.gb_interface = QGroupBox(self.tab_general)

        layout_group = QVBoxLayout(self.gb_interface)

        layout_lang = QHBoxLayout()
        layout_theme = QHBoxLayout()

        self.lbl_language = QLabel(self.gb_interface)
        self.lbl_language_authors = QLabel(self.gb_interface)
        self.lbl_language_hint = QLabel(self.gb_interface)
        self.cb_language = QComboBox(self.gb_interface)

        self.lbl_theme = QLabel(self.gb_interface)
        self.lbl_theme_hint = QLabel(self.gb_interface)
        self.cb_theme = QComboBox(self.gb_interface)

        self.lbl_language_hint.setWordWrap(True)
        self.lbl_language_hint.setObjectName('muted')

        self.lbl_language.setMinimumHeight(26)
        self.lbl_theme.setMinimumHeight(26)

        self.lbl_theme_hint.setVisible(False)
        self.lbl_theme_hint.setWordWrap(True)
        self.lbl_theme_hint.setObjectName('muted')

        layout_lang_lbl = QVBoxLayout()
        layout_lang_authors = QHBoxLayout()
        layout_lang_hint = QVBoxLayout()

        layout_theme_lbl = QVBoxLayout()
        layout_theme_plug = QHBoxLayout()
        layout_theme_hint = QVBoxLayout()

        layout_lang_authors.addWidget(self.cb_language)
        layout_lang_authors.addWidget(self.lbl_language_authors)
        layout_lang_authors.addStretch()

        layout_lang_lbl.addWidget(self.lbl_language)
        layout_lang_lbl.addStretch()

        layout_lang_hint.addLayout(layout_lang_authors)
        layout_lang_hint.addWidget(self.lbl_language_hint)

        layout_lang.addLayout(layout_lang_lbl)
        layout_lang.addLayout(layout_lang_hint)

        layout_theme_lbl.addWidget(self.lbl_theme)
        layout_theme_lbl.addStretch()

        layout_theme_plug.addWidget(self.cb_theme)
        layout_theme_plug.addStretch()

        layout_theme_hint.addLayout(layout_theme_plug)
        layout_theme_hint.addWidget(self.lbl_theme_hint)

        layout_theme.addLayout(layout_theme_lbl)
        layout_theme.addLayout(layout_theme_hint)

        self.lbl_language.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.lbl_theme.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.lbl_language.setMinimumWidth(85)
        self.lbl_theme.setMinimumWidth(85)

        layout_group.addLayout(layout_lang)
        layout_group.addLayout(layout_theme)

        vlayout.addWidget(self.gb_interface)

        gbox = QGroupBox(self.tab_general)
        layout_group = QVBoxLayout(gbox)

        self.cb_backup = QCheckBox(gbox)
        self.cb_experemental = QCheckBox(gbox)
        self.cb_strong = QCheckBox(gbox)
        self.cb_auto_update = QCheckBox(gbox)

        layout_group.addWidget(self.cb_backup)
        layout_group.addWidget(self.cb_experemental)
        layout_group.addWidget(self.cb_strong)
        layout_group.addWidget(self.cb_auto_update)

        vlayout.addWidget(gbox)

        self.gb_lang = QGroupBox(self.tab_general)

        layout_lang = QHBoxLayout(self.gb_lang)

        self.label_source = QLabel(self.gb_lang)
        self.label_dest = QLabel(self.gb_lang)

        self.cb_source = QComboBox(self.gb_lang)
        self.cb_dest = QComboBox(self.gb_lang)

        layout_lang.addStretch()
        layout_lang.addWidget(self.label_source)
        layout_lang.addWidget(self.cb_source)
        layout_lang.addStretch()
        layout_lang.addWidget(self.label_dest)
        layout_lang.addWidget(self.cb_dest)
        layout_lang.addStretch()

        vlayout.addWidget(self.gb_lang)

        vlayout.addStretch()

    def build_translators_tab(self):
        vlayout = QVBoxLayout(self.tab_translators)
        vlayout.setSpacing(8)

        hint_row = QHBoxLayout()
        self.lbl_ai_hint = QLabel(self.tab_translators)
        self.lbl_ai_hint.setWordWrap(True)
        self.lbl_ai_hint.setObjectName('muted')
        self.btn_transcrypt = QPushButton(self.tab_translators)
        self.btn_transcrypt.setAutoDefault(False)
        hint_row.addWidget(self.lbl_ai_hint, 1)
        hint_row.addWidget(self.btn_transcrypt, alignment=Qt.AlignTop)
        vlayout.addLayout(hint_row)

        self.lbl_api_broken = QLabel(self.tab_translators)
        self.lbl_api_broken.setWordWrap(True)
        self.lbl_api_broken.setVisible(False)
        vlayout.addWidget(self.lbl_api_broken)

        def field(parent, form, echo=False):
            edit = QLineEdit(parent)
            if echo:
                edit.setEchoMode(QLineEdit.Password)
            label = QLabel(parent)
            form.addRow(label, edit)
            return label, edit

        # Gemini
        self.gb_gemini = QGroupBox(self.tab_translators)
        form = QFormLayout(self.gb_gemini)
        self.lbl_gemini_key, self.txt_gemini_key = field(self.gb_gemini, form, True)
        self.lbl_gemini_model, self.txt_gemini_model = field(self.gb_gemini, form)
        vlayout.addWidget(self.gb_gemini)

        # OpenAI e compatíveis (ChatGPT, DeepSeek, Grok, Groq, OpenRouter, Ollama, LM Studio ...)
        self.gb_openai = QGroupBox(self.tab_translators)
        form = QFormLayout(self.gb_openai)
        self.lbl_openai_url, self.txt_openai_url = field(self.gb_openai, form)
        self.lbl_openai_key, self.txt_openai_key = field(self.gb_openai, form, True)
        self.lbl_openai_model, self.txt_openai_model = field(self.gb_openai, form)
        vlayout.addWidget(self.gb_openai)

        # Claude
        self.gb_claude = QGroupBox(self.tab_translators)
        form = QFormLayout(self.gb_claude)
        self.lbl_claude_key, self.txt_claude_key = field(self.gb_claude, form, True)
        self.lbl_claude_model, self.txt_claude_model = field(self.gb_claude, form)
        vlayout.addWidget(self.gb_claude)

        vlayout.addStretch()

    def build_dictionaries_tab(self):
        vlayout = QVBoxLayout(self.tab_dictionaries)
        vlayout.setSpacing(8)

        self.gb_path = QGroupBox(self.tab_dictionaries)

        layout_path = QHBoxLayout(self.gb_path)

        self.txt_path = QLineEdit(self.gb_path)

        self.btn_path = QPushButton(self.gb_path)
        self.btn_path.setText('...')
        self.btn_path.setAutoDefault(False)

        layout_path.addWidget(self.txt_path)
        layout_path.addWidget(self.btn_path)

        vlayout.addWidget(self.gb_path)

        self.tableview = QTableView(self.tab_dictionaries)
        self.tableview.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tableview.setAutoScroll(False)
        self.tableview.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tableview.setSelectionMode(QAbstractItemView.NoSelection)
        self.tableview.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableview.setShowGrid(False)
        self.tableview.setGridStyle(Qt.NoPen)
        self.tableview.setWordWrap(False)
        self.tableview.horizontalHeader().setVisible(False)

        header = self.tableview.verticalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setDefaultSectionSize(26)
        header.setVisible(False)

        self.btn_build = QPushButton(self.tab_dictionaries)
        self.btn_build.setAutoDefault(False)

        vlayout.addWidget(self.tableview)
        vlayout.addWidget(self.btn_build)
