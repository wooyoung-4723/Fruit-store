import sys
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from db_connect import DB, DB_CONFIG


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("과일 재고 관리")
        self.db = DB(**DB_CONFIG)

        self.loading = False
        self.change_ids = set()

        central = QWidget()
        self.setCentralWidget(central)
        vbox = QVBoxLayout(central)

        top = QHBoxLayout()
        self.input_name = QLineEdit()
        self.input_price = QLineEdit()
        self.input_quantity = QLineEdit()

        self.btn_add = QPushButton("새로운 과일 추가")
        self.btn_delete = QPushButton("삭제")
        self.btn_save = QPushButton("저장")

        self.btn_add.clicked.connect(self.add_fruit)
        self.btn_delete.clicked.connect(self.delete_selected)
        self.btn_save.clicked.connect(self.save_changes)

        top.addWidget(QLabel("과일이름"))
        top.addWidget(self.input_name)
        top.addWidget(QLabel("가격"))
        top.addWidget(self.input_price)
        top.addWidget(QLabel("재고량"))
        top.addWidget(self.input_quantity)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_delete)
        top.addWidget(self.btn_save)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["제품ID", "과일이름", "가격", "수량"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)

        vbox.addLayout(top)
        vbox.addWidget(self.table)

        self.btn_delete.setEnabled(False)
        self.btn_save.setEnabled(False)

        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        self.table.itemChanged.connect(self.on_item_change)

        self.load_fruits()

    def on_selection_changed(self):
        self.btn_delete.setEnabled(len(self.table.selectedItems()) > 0)

    def load_fruits(self):
        self.loading = True
        self.change_ids.clear()
        self.btn_save.setEnabled(False)

        rows = self.db.view()
        self.table.setRowCount(len(rows))

        for r, (fid, name, price, quantity) in enumerate(rows):
            item_id = QTableWidgetItem(str(fid))
            item_id.setFlags(item_id.flags() & ~Qt.ItemIsEditable)

            item_name = QTableWidgetItem(str(name))
            item_price = QTableWidgetItem(str(price))
            item_quantity = QTableWidgetItem(str(quantity))

            self.table.setItem(r, 0, item_id)
            self.table.setItem(r, 1, item_name)
            self.table.setItem(r, 2, item_price)
            self.table.setItem(r, 3, item_quantity)

            for c in range(4):
                it = self.table.item(r, c)
                if it is not None:
                    it.setBackground(Qt.white)

        self.table.resizeColumnsToContents()
        self.loading = False

    def add_fruit(self):
        name = self.input_name.text().strip()
        price = self.input_price.text().strip()
        quantity = self.input_quantity.text().strip()

        if not name or not price or not quantity:
            QMessageBox.warning(self, "오류", "과일명/가격/수량을 입력해주세요!")
            return

        if not name.strip():
            QMessageBox.warning(self, "오류", "과일명은 비워둘 수 없습니다")
            return

        try:
            price_i = int(price)
            quantity_i = int(quantity)
        except ValueError:
            QMessageBox.warning(self, "오류", "가격과 수량은 숫자로 입력해주세요!")
            return

        if price_i < 0 or quantity_i < 0:
            QMessageBox.warning(self, "오류", "가격과 수량은 0 이상이어야 합니다!")
            return

        ok = self.db.insert_fruit(name, price_i, quantity_i)
        if ok:
            QMessageBox.information(self, "완료", "추가되었습니다.")
            self.input_name.clear()
            self.input_price.clear()
            self.input_quantity.clear()
            self.load_fruits()
        else:
            QMessageBox.critical(self, "실패", "추가 중 오류가 발생했습니다.")

    def delete_selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "오류", "삭제할 항목을 선택해주세요!")
            return

        if self.change_ids:
            res = QMessageBox.question(
                self,
                "경고",
                "저장하지 않은 변경사항이 있습니다. 삭제를 계속할까요?",
                QMessageBox.Yes | QMessageBox.No
            )
            if res != QMessageBox.Yes:
                return

        fid_item = self.table.item(row, 0)
        if fid_item is None:
            QMessageBox.warning(self, "오류", "선택된 항목의 ID를 찾을 수 없습니다.")
            return

        fid = int(fid_item.text())

        res = QMessageBox.question(
            self,
            "삭제 확인",
            f"ID {fid} 항목을 삭제할까요?",
            QMessageBox.Yes | QMessageBox.No
        )
        if res != QMessageBox.Yes:
            return

        ok = self.db.delete_fruit(fid)
        if ok:
            self.load_fruits()
            QMessageBox.information(self, "완료", "삭제되었습니다.")
        else:
            QMessageBox.critical(self, "실패", "삭제 중 오류가 발생했습니다.")

    def on_item_change(self, item):
        if self.loading:
            return

        r = item.row()
        id_item = self.table.item(r, 0)
        if id_item is None:
            return

        fid = int(id_item.text())
        self.change_ids.add(fid)
        self.btn_save.setEnabled(True)

        for c in range(4):
            it = self.table.item(r, c)
            if it is not None:
                it.setBackground(Qt.yellow)

    def save_changes(self):
        if not self.change_ids:
            QMessageBox.information(self, "안내", "저장할 변경사항이 없습니다.")
            return

        updates = []
        bad = []

        for r in range(self.table.rowCount()):
            id_item = self.table.item(r, 0)
            if id_item is None:
                continue

            fid = int(id_item.text())
            if fid not in self.change_ids:
                continue

            name = (self.table.item(r, 1).text() if self.table.item(r, 1) else "").strip()
            price_s = (self.table.item(r, 2).text() if self.table.item(r, 2) else "").strip()
            quantity_s = (self.table.item(r, 3).text() if self.table.item(r, 3) else "").strip()

            if not name:
                bad.append(f"ID {fid}: 과일 이름이 비어있음")
                continue

            try:
                price = int(price_s)
                quantity = int(quantity_s)
            except ValueError:
                bad.append(f"ID {fid}: 가격/수량이 숫자가 아님")
                continue

            if price < 0 or quantity < 0:
                bad.append(f"ID {fid}: 가격/수량은 0 이상")
                continue

            updates.append((fid, name, price, quantity))

        if bad:
            QMessageBox.warning(self, "저장 실패", "아래 항목을 확인해주세요:\n\n" + "\n".join(bad))
            return

        ok = self.db.update_fruit(updates)
        if ok:
            self.load_fruits()
            QMessageBox.information(self, "완료", "저장되었습니다.")
        else:
            self.load_fruits()
            QMessageBox.critical(self, "실패", "저장 중 오류가 발생했습니다. (전체 롤백)")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())