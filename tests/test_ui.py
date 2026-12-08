import os
import pytest
from PySide6.QtWidgets import QApplication
from app.database.db import Database
from app.ui.main_window import MainWindow
from app.ui.target_dialog import MetricTargetDialog
from app.ui.nfr_questionnaire_dialog import NFRAttributeQuestionnaireDialog
from app.services.catalog_service import QualityCatalogService

# Use offscreen platform for headless Qt testing
os.environ["QT_QPA_PLATFORM"] = "offscreen"


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_main_window_components(qapp):
    db = Database.get_instance()
    window = MainWindow(db)

    assert window.windowTitle().startswith("ReqMap")
    assert window.explorer is not None
    assert window.req_table_view is not None
    assert window.nfr_panel is not None

    # Check that requirements are populated in table
    assert window.req_table_view.table.rowCount() >= 8

    # Find and select an FR row
    fr_row = None
    nfr_row = None
    for r in range(window.req_table_view.table.rowCount()):
        badge = window.req_table_view.table.cellWidget(r, 1)
        if badge and badge.text() == "FR" and fr_row is None:
            fr_row = r
        elif badge and badge.text() == "NFR" and nfr_row is None:
            nfr_row = r

    assert fr_row is not None
    assert nfr_row is not None

    # Test selecting FR
    window.req_table_view.table.selectRow(fr_row)
    selected_req = window.req_table_view.get_selected_requirement()
    assert selected_req is not None
    assert selected_req.type == "FR"

    # Verify NFR panel loaded the selected requirement and enabled edit button
    assert window.nfr_panel.current_req.id == selected_req.id
    assert window.nfr_panel.btn_edit_req.isEnabled() is True
    assert window.nfr_panel.btn_add_target is not None

    # Test selecting NFR
    window.req_table_view.table.selectRow(nfr_row)
    selected_nfr = window.req_table_view.get_selected_requirement()
    assert selected_nfr is not None
    assert selected_nfr.type == "NFR"
    assert window.nfr_panel.current_req.id == selected_nfr.id
    assert window.nfr_panel.btn_edit_req.isEnabled() is True

    # Toggle theme (initial is Light mode: is_dark_theme == False)
    assert window.is_dark_theme is False
    window.toggle_theme()
    assert window.is_dark_theme is True
    window.toggle_theme()
    assert window.is_dark_theme is False

    # Test toggling Left Panel (Explorer)
    window.show()
    assert window.explorer.isVisible() is True
    window.toggle_left_panel(False)
    assert window.explorer.isVisible() is False
    window.toggle_left_panel(True)
    assert window.explorer.isVisible() is True

    # Test toggling Right Panel (Mapping & Analysis)
    assert window.nfr_panel.isVisible() is True
    window.toggle_right_panel(False)
    assert window.nfr_panel.isVisible() is False
    window.toggle_right_panel(True)
    assert window.nfr_panel.isVisible() is True

    window.close()


def test_metric_target_dialog_cascade(qapp):
    db = Database.get_instance()
    catalog_service = QualityCatalogService(db)

    dlg = MetricTargetDialog(catalog_service=catalog_service)
    assert dlg.qc_combo.count() == 8
    assert dlg.qsc_combo.count() > 0
    assert dlg.qm_combo.count() > 0

    data = dlg.get_target_data()
    assert data["quality_measure_id"] is not None
    assert data["operator"] in ["<=", ">=", "=", "<", ">", "range"]
    assert len(data["target_value"]) > 0

    dlg.close()


def test_nfr_questionnaire_dialog_sequential_flow(qapp):
    # Scenario 1: Answer Yes on Q1, Q5, Q6, Q7 and No on others
    dlg = NFRAttributeQuestionnaireDialog(req_label="FR-001 - Test", allow_manual_fallback=True)
    assert dlg.current_index == 0
    assert "The function runs according to the actor" in dlg.question_lbl.text()

    # Q1: Yes -> Functional Suitability
    dlg.btn_yes.click()
    assert dlg.current_index == 1
    assert "CRUD" in dlg.question_lbl.text()

    # Q2: No -> skip Performance Efficiency
    dlg.btn_no.click()
    assert dlg.current_index == 2
    assert "file transfer" in dlg.question_lbl.text()

    # Q3: No -> skip Compatibility
    dlg.btn_no.click()
    assert dlg.current_index == 3
    assert "reduce human error" in dlg.question_lbl.text()

    # Q4: Yes, then Back to change to No
    dlg.btn_yes.click()
    assert dlg.current_index == 4
    dlg.btn_back.click()
    assert dlg.current_index == 3
    dlg.btn_no.click()
    assert dlg.current_index == 4
    assert "Failure/error detection" in dlg.question_lbl.text()

    # Q5: Yes -> Reliability Measures
    dlg.btn_yes.click()
    assert dlg.current_index == 5
    assert "Security" in dlg.question_lbl.text()

    # Q6: Yes -> Security
    dlg.btn_yes.click()
    assert dlg.current_index == 6
    assert "Module-related functions" in dlg.question_lbl.text()

    # Q7: Yes -> Maintainability
    dlg.btn_yes.click()
    assert dlg.current_index == 7
    assert "Configuring apps" in dlg.question_lbl.text()

    # Q8: No -> should show summary page (index 1)
    dlg.btn_no.click()
    assert dlg.stack.currentIndex() == 1

    selected = dlg.get_selected_questions()
    assert [q["attribute_label"] for q in selected] == [
        "Functional Suitability",
        "Reliability Measures",
        "Security",
        "Maintainability",
    ]
    assert dlg.get_selected_fr_codes() == ["FRC-1", "FRC-5", "FRC-6", "FRC-7"]

    dlg.btn_summary_finish.click()
    assert dlg.proceed_to_manual is False
    dlg.close()


def test_nfr_questionnaire_dialog_all_no_falls_back_to_manual(qapp):
    # Scenario 2: Answer No to all 8 questions -> automatically proceeds to manual mapping
    dlg = NFRAttributeQuestionnaireDialog(req_label="FR-002 - Test", allow_manual_fallback=True)
    for _ in range(8):
        dlg.btn_no.click()

    assert dlg.get_selected_questions() == []
    assert dlg.proceed_to_manual is True
    dlg.close()
