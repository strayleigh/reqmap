"""
Guided NFR Attribute Questionnaire Dialog.
Asks 8 sequential Yes/No questions before manual attribute addition.
Answering 'Yes' automatically queues the corresponding ISO/IEC 25023 NFR attribute;
answering 'No' skips to the next question.
"""
from typing import List, Dict, Any, Optional, Set
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QProgressBar, QStackedWidget, QWidget, QScrollArea
)
from PySide6.QtCore import Qt
from app.core.constants import NFR_ATTRIBUTE_QUESTIONS


class NFRAttributeQuestionnaireDialog(QDialog):
    """
    Sequential 8-question wizard to automatically identify and add ISO/IEC 25023 NFR attributes
    before falling back to manual mapping.
    """

    def __init__(
        self,
        req_label: str = "",
        existing_fr_codes: Optional[Set[str]] = None,
        allow_manual_fallback: bool = True,
        parent=None
    ):
        super().__init__(parent)
        self.req_label = req_label
        self.existing_fr_codes: Set[str] = set(existing_fr_codes or set())
        self.allow_manual_fallback = allow_manual_fallback

        self.questions = list(NFR_ATTRIBUTE_QUESTIONS)
        self.answers: Dict[int, bool] = {}  # step index (0..7) -> True/False
        self.current_index: int = 0
        self.proceed_to_manual: bool = False

        self.setWindowTitle("Identifikasi Atribut NFR (Kuesioner Berurutan)")
        self.resize(620, 420)
        self.setMinimumSize(540, 380)
        self.init_ui()
        self.update_question_view()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # Top Context Header
        if self.req_label:
            req_ctx = QLabel(f"Requirement: {self.req_label}")
            req_ctx.setObjectName("ruleLabel")
            req_ctx.setWordWrap(True)
            main_layout.addWidget(req_ctx)

        # Progress Row
        progress_row = QHBoxLayout()
        self.step_lbl = QLabel("Pertanyaan 1 dari 8")
        self.step_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        self.progress_pct_lbl = QLabel("1 / 8")
        self.progress_pct_lbl.setObjectName("mutedHint")
        progress_row.addWidget(self.step_lbl)
        progress_row.addStretch()
        progress_row.addWidget(self.progress_pct_lbl)
        main_layout.addLayout(progress_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(len(self.questions))
        self.progress_bar.setValue(1)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        main_layout.addWidget(self.progress_bar)

        # Stacked Pages: Page 0 = Sequential Questions, Page 1 = Summary
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_question_page())
        self.stack.addWidget(self._build_summary_page())
        main_layout.addWidget(self.stack, stretch=1)

    def _build_question_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)

        # Question Card
        card = QFrame()
        card.setObjectName("suggestionCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(10)

        self.card_badge_lbl = QLabel("ISO/IEC 25023 NFR Attribute")
        self.card_badge_lbl.setObjectName("mutedHint")
        card_layout.addWidget(self.card_badge_lbl)

        self.question_lbl = QLabel("")
        self.question_lbl.setWordWrap(True)
        self.question_lbl.setStyleSheet("font-size: 16px; font-weight: 600; line-height: 1.4;")
        card_layout.addWidget(self.question_lbl)

        self.attr_hint_lbl = QLabel("")
        self.attr_hint_lbl.setWordWrap(True)
        self.attr_hint_lbl.setObjectName("ruleLabel")
        card_layout.addWidget(self.attr_hint_lbl)

        self.existing_hint_lbl = QLabel("")
        self.existing_hint_lbl.setWordWrap(True)
        self.existing_hint_lbl.setObjectName("mutedHint")
        self.existing_hint_lbl.hide()
        card_layout.addWidget(self.existing_hint_lbl)

        card_layout.addStretch()

        # Primary Yes / No Answer Buttons
        answer_row = QHBoxLayout()
        answer_row.setSpacing(12)

        self.btn_yes = QPushButton("Ya — Tambahkan Atribut")
        self.btn_yes.setObjectName("successButton")
        self.btn_yes.setMinimumHeight(40)
        self.btn_yes.clicked.connect(self._on_yes_clicked)

        self.btn_no = QPushButton("Tidak — Lewati")
        self.btn_no.setMinimumHeight(40)
        self.btn_no.clicked.connect(self._on_no_clicked)

        answer_row.addWidget(self.btn_yes, stretch=1)
        answer_row.addWidget(self.btn_no, stretch=1)
        card_layout.addLayout(answer_row)

        layout.addWidget(card, stretch=1)

        # Live preview of selected NFR attributes so far
        self.selected_preview_lbl = QLabel("Atribut NFR terpilih: Belum ada")
        self.selected_preview_lbl.setWordWrap(True)
        self.selected_preview_lbl.setObjectName("mutedHint")
        layout.addWidget(self.selected_preview_lbl)

        # Bottom Navigation Row
        nav_row = QHBoxLayout()
        nav_row.setSpacing(8)

        self.btn_back = QPushButton("← Kembali")
        self.btn_back.clicked.connect(self.go_back)
        nav_row.addWidget(self.btn_back)

        nav_row.addStretch()

        if self.allow_manual_fallback:
            self.btn_skip_manual = QPushButton("Lewati ke Tambah Manual...")
            self.btn_skip_manual.setToolTip("Langsung buka form penambahan atribut ISO/IEC 25023 manual")
            self.btn_skip_manual.clicked.connect(self.on_skip_to_manual)
            nav_row.addWidget(self.btn_skip_manual)

        self.btn_cancel = QPushButton("Batal")
        self.btn_cancel.clicked.connect(self.reject)
        nav_row.addWidget(self.btn_cancel)

        layout.addLayout(nav_row)
        return page

    def _build_summary_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(12)

        card = QFrame()
        card.setObjectName("suggestionCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(8)

        self.summary_title_lbl = QLabel("Ringkasan Atribut NFR Otomatis")
        self.summary_title_lbl.setStyleSheet("font-size: 15px; font-weight: 600;")
        card_layout.addWidget(self.summary_title_lbl)

        self.summary_desc_lbl = QLabel(
            "Atribut NFR berikut akan ditambahkan secara otomatis berdasarkan jawaban Anda:"
        )
        self.summary_desc_lbl.setWordWrap(True)
        self.summary_desc_lbl.setObjectName("explanationLabel")
        card_layout.addWidget(self.summary_desc_lbl)

        self.summary_scroll = QScrollArea(card)
        self.summary_scroll.setWidgetResizable(True)
        self.summary_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.summary_container = QWidget()
        summary_container_layout = QVBoxLayout(self.summary_container)
        summary_container_layout.setContentsMargins(2, 4, 2, 4)

        self.summary_list_lbl = QLabel("", self.summary_container)
        self.summary_list_lbl.setWordWrap(True)
        self.summary_list_lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.summary_list_lbl.setStyleSheet("font-size: 13px; padding: 4px 2px;")
        summary_container_layout.addWidget(self.summary_list_lbl)
        summary_container_layout.addStretch()

        self.summary_scroll.setWidget(self.summary_container)
        card_layout.addWidget(self.summary_scroll, stretch=1)

        layout.addWidget(card, stretch=1)

        # Summary Action Row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_summary_back = QPushButton("← Kembali")
        self.btn_summary_back.clicked.connect(self.go_back_from_summary)
        btn_row.addWidget(self.btn_summary_back)

        btn_row.addStretch()

        self.btn_summary_cancel = QPushButton("Batal")
        self.btn_summary_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_summary_cancel)

        self.btn_summary_manual = QPushButton("Tambahkan & Lanjut Manual...")
        self.btn_summary_manual.setToolTip("Simpan atribut NFR di atas lalu buka form tambah manual")
        self.btn_summary_manual.clicked.connect(self.on_finish_and_manual)
        if not self.allow_manual_fallback:
            self.btn_summary_manual.hide()
        btn_row.addWidget(self.btn_summary_manual)

        self.btn_summary_finish = QPushButton("Tambahkan Atribut NFR")
        self.btn_summary_finish.setObjectName("primaryButton")
        self.btn_summary_finish.clicked.connect(self.on_finish_only)
        btn_row.addWidget(self.btn_summary_finish)

        layout.addLayout(btn_row)
        return page

    def update_question_view(self):
        total = len(self.questions)
        q = self.questions[self.current_index]
        step_num = self.current_index + 1

        self.stack.setCurrentIndex(0)
        self.step_lbl.setText(f"Pertanyaan {step_num} dari {total}")
        self.progress_pct_lbl.setText(f"{step_num} / {total}")
        self.progress_bar.setValue(step_num)

        self.card_badge_lbl.setText(f"Pertanyaan #{step_num} • Target Atribut: {q['qc_code']} ({q['attribute_label']})")
        self.question_lbl.setText(f"{step_num}. {q['question']}")
        self.attr_hint_lbl.setText(
            f"Jika Ya → Otomatis menambahkan atribut NFR: {q['attribute_label']} ({q['qc_code']}).\n"
            f"Jika Tidak → Lanjut ke pertanyaan berikutnya."
        )

        if q["fr_char_code"] in self.existing_fr_codes:
            self.existing_hint_lbl.setText(
                f"Catatan: Atribut {q['attribute_label']} ({q['fr_char_code']}) sudah terhubung pada requirement ini."
            )
            self.existing_hint_lbl.show()
        else:
            self.existing_hint_lbl.hide()

        self.btn_back.setEnabled(self.current_index > 0)
        self._refresh_selected_preview()

    def _refresh_selected_preview(self):
        selected = self.get_selected_questions()
        if selected:
            names = ", ".join(q["attribute_label"] for q in selected)
            self.selected_preview_lbl.setText(f"Atribut NFR terpilih ({len(selected)}): {names}")
        else:
            self.selected_preview_lbl.setText("Atribut NFR terpilih: Belum ada")

    def _on_yes_clicked(self):
        self.answer_current(True)

    def _on_no_clicked(self):
        self.answer_current(False)

    def answer_current(self, is_yes: bool):
        self.answers[self.current_index] = is_yes
        if self.current_index < len(self.questions) - 1:
            self.current_index += 1
            self.update_question_view()
        else:
            # Completed question 8
            selected = self.get_selected_questions()
            if not selected and self.allow_manual_fallback:
                # None selected -> proceed directly to manual attribute dialog
                self.proceed_to_manual = True
                self.accept()
            else:
                self.show_summary()

    def go_back(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.update_question_view()

    def show_summary(self):
        selected = self.get_selected_questions()
        self.stack.setCurrentIndex(1)
        self.step_lbl.setText("Selesai — Konfirmasi Atribut NFR")
        self.progress_pct_lbl.setText(f"{len(self.questions)} / {len(self.questions)}")
        self.progress_bar.setValue(len(self.questions))

        if selected:
            lines = [
                f"✓  {idx}. {q['attribute_label']} ({q['qc_code']})"
                for idx, q in enumerate(selected, start=1)
            ]
            self.summary_title_lbl.setText(f"{len(selected)} Atribut NFR Siap Ditambahkan Otomatis")
            self.summary_desc_lbl.setText(
                "Berdasarkan jawaban Anda, atribut NFR ISO/IEC 25023 berikut akan otomatis ditambahkan:"
            )
            self.summary_list_lbl.setText("\n".join(lines))
            self.btn_summary_finish.setText("Tambahkan Atribut NFR")
            if self.allow_manual_fallback:
                self.btn_summary_manual.show()
        else:
            self.summary_title_lbl.setText("Tidak Ada Atribut NFR yang Dipilih")
            self.summary_desc_lbl.setText("Anda menjawab Tidak pada seluruh pertanyaan.")
            self.summary_list_lbl.setText("Tidak ada atribut yang dipilih.")
            self.btn_summary_finish.setText("Selesai")
            self.btn_summary_manual.hide()

    def go_back_from_summary(self):
        self.current_index = len(self.questions) - 1
        self.update_question_view()

    def on_skip_to_manual(self):
        self.proceed_to_manual = True
        self.accept()

    def on_finish_only(self):
        self.proceed_to_manual = False
        self.accept()

    def on_finish_and_manual(self):
        self.proceed_to_manual = True
        self.accept()

    def get_selected_questions(self) -> List[Dict[str, Any]]:
        return [
            self.questions[idx]
            for idx in range(len(self.questions))
            if self.answers.get(idx) is True
        ]

    def get_selected_fr_codes(self) -> List[str]:
        return [q["fr_char_code"] for q in self.get_selected_questions()]
