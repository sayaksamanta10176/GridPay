import sys
import os
import time
import pandas as pd
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QPushButton, QFileDialog,
    QTableWidget, QTableWidgetItem, QMessageBox, QTextEdit
)
from PyQt5.QtGui import QColor
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QMutex, QWaitCondition

from BIHAR.North_Bihar.bihr_nbp import nbp_payment
from BIHAR.South_Bihar.bihr_sbp import sbp_payment
from ASSAM.APDCL.APDCL_payment import pay_apdcl
from ASSAM.APDCL_prepaid.APDCL_prepaid_payment import apdcl_prepaid_pay
from GUJARAT.DGVCL.dgvcl_pay import pay_dgvcl
from GUJARAT.MGVCL.mgvcl_pay import pay_mgvcl
from GUJARAT.PGVCL.pgvcl_pay import pay_pgvcl
from GUJARAT.UGVCL.ugvcl_pay import pay_ugvcl
from KARNATAKA.BESCOM.bescom_pay import pay_bescom
from KARNATAKA.GESCOM.gescom_pay import pay_gescom
from KARNATAKA.HESCOM.hescom_pay import pay_hescom
from KARNATAKA.MESCOM.mescom_pay import pay_mescom
from KARNATAKA_RURAL.HESCOM_RURAL.hescom_rural_pay import pay_hescom_rural
from KARNATAKA_RURAL.GESCOM_RURAL.gescom_rural_pay import pay_gescom_rural
from WEST_BENGAL.WBSEDCL.wbsedcl_pay import pay_wbsedcl
from MP.mp_west_pay import pay_mp_west
from MP.mp_east_pay import pay_mp_east
from MP.mp_central import pay_mp_central

PAYMENT_LOG_FILE = "payment_status_log.txt"
PAY_ID_LOG = "pay_id_status_log.txt"

def read_payment_log():
    """Reads the payment log file and returns a dict: {consumer_id: {date: status}}"""
    log = {}
    if not os.path.exists(PAYMENT_LOG_FILE):
        return log
    with open(PAYMENT_LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            # Format: Status: status value , Consumer Id : consumer id value, Date: current date
            try:
                parts = line.split(",")
                status = parts[0].split(":", 1)[1].strip()
                consumer_id = parts[1].split(":", 1)[1].strip()
                date = parts[2].split(":", 1)[1].strip()
                if consumer_id not in log:
                    log[consumer_id] = {}
                log[consumer_id][date] = status
            except Exception:
                continue
    return log

def payment_id_log():
    if not os.path.exists(PAY_ID_LOG):
        try:
            with open(PAY_ID_LOG, 'w') as f:
                pass
        except OSError as e:
            print(f'Error creating file {e}', PAY_ID_LOG)

def write_payment_log(status, consumer_id, date, otp_status=None):
    # If otp_status is not provided, set it based on status
    if otp_status is None:
        otp_status_str = "Success" if status == "Success" else "Failure"
    else:
        otp_status_str = otp_status
    with open(PAYMENT_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"OTP Status: {otp_status_str} ,Status: {status} , Consumer Id : {consumer_id}, Date: {date}\n")

def validate_data(file_path):
    try:
        if not os.path.exists(file_path):
            return False, "File does not exist.", [], [], []

        df = pd.read_excel(file_path, dtype=str)
        if df.empty:
            return False, "Excel file is empty.", [], [], []

        required_columns = ['payment_id', 'discom', 'consumer', 'billdate', 'duedate', 'name', 'amount', 'card', 'mobile']
        if not all(col in df.columns for col in required_columns):
            return False, "Missing required columns in Excel file.", [], [], []

        consumer_ids = set()
        payment_ids = set()
        validation_log = []
        valid_rows = []
        failed_rows = []
        header = df.columns.tolist()
        valid_discoms = ["APDCL","APDCL_PREPAID","SBPDCL", "NBPDCL","DGVCL","MGVCL","PGVCL","UGVCL","BESCOM","CESCOM","GESCOM","HESCOM","MESCOM","WBSEDCL","MPPKVVCL_WEST","MPPKVVCL_EAST","MPPKVVCL_CENTRAL","HESCOM_RURAL","GESCOM_RURAL"]

        for index, row in df.iterrows():
            row_valid = True
            issues = []

            payment_id = str(row['payment_id']).strip()
            discom = str(row['discom']).strip().upper()
            consumer = str(row['consumer']).strip()
            billdate_str = str(row['billdate']).strip()
            duedate_str = str(row['duedate']).strip()
            name = str(row['name']).strip()
            amount_str = str(row['amount']).strip()
            card = str(row['card']).strip()
            mobile = str(row['mobile']).strip()

            # Blank field check
            for field in [card, mobile, consumer, discom, name, amount_str, billdate_str, duedate_str]:
                if not field:
                    row_valid = False
                    issues.append("One or more required fields are blank")
                    break

            # Payment ID duplicate check
            if payment_id in payment_ids:
                row_valid = False
                issues.append("Duplicate Payment ID")
            payment_ids.add(payment_id)

            # Card number: 19 digits and numeric
            if len(card) != 16 or not card.isdigit():
                row_valid = False
                issues.append("Invalid Card Number")

            # Mobile number: 10 digits, starts with 6-9
            if len(mobile) != 10 or not mobile.isdigit() or mobile[0] not in "6789":
                row_valid = False
                issues.append("Invalid Mobile Number")

            if 5 <= len(consumer) <= 12:
                pass
            else:
                row_valid = False
                issues.append("Consumer number too long or short")
                
            if discom != 'MPPKVVCL_WEST' and discom != 'MPPKVVCL_CENTRAL' and discom != 'MPPKVVCL_EAST' and discom != 'GESCOM_RURAL':
                if not consumer.isdigit():
                    row_valid = False
                    issues.append("Consumer number should be numeric")

            df.loc[index, 'consumer'] = consumer

            # Duplicate Consumer ID check
            if consumer in consumer_ids:
                row_valid = False
                issues.append("Duplicate Consumer ID")
            consumer_ids.add(consumer)

            # Amount validation
            try:
                amount = float(amount_str)
                if amount <= 0:
                    row_valid = False
                    issues.append("Amount must be > 0")
                elif amount > 100000:
                    row_valid = False
                    issues.append("Amount too high (> ₹1,00,000)")
            except ValueError:
                row_valid = False
                issues.append("Invalid amount format")

            # Date parsing + sanity check
            try:
                billdate = pd.to_datetime(billdate_str, errors='raise')
                duedate = pd.to_datetime(duedate_str, errors='raise')
                if billdate > duedate:
                    row_valid = False
                    issues.append("Bill date is after due date")
                elif billdate.year < 2020 or duedate.year > datetime.now().year + 1:
                    row_valid = False
                    issues.append("Unrealistic bill/due date")
            except Exception:
                row_valid = False
                issues.append("Invalid date format")

            # Discom validation
            if discom not in valid_discoms:
                row_valid = False
                issues.append("Invalid Discom")

            # Final result logging
            if row_valid:
                valid_rows.append(row.tolist())
                validation_log.append(f"Row {index + 2} (Consumer: {consumer}) passed all validations.")
            else:
                failed_rows.append((row.tolist(), issues))
                validation_log.append(f"Row {index + 2} (Consumer: {consumer}) failed: {', '.join(issues)}")

        if not valid_rows:
            return False, "All rows failed validation.", [], [], validation_log

        return True, "Validation passed.", [header] + valid_rows, failed_rows, validation_log
    except Exception as e:
        return False, f"Validation error: {str(e)}", [], [], []

class PaymentWorker(QThread):
    progress = pyqtSignal(int, str, str, list)  # row_index, message, color, excel_val
    finished = pyqtSignal(bool)  # True if all successful, False if any failures
    error = pyqtSignal(str, int)  # error message, last processed row index

    def __init__(self, valid_data_sheet, receipt_dir):
        super().__init__()
        self.valid_data_sheet = valid_data_sheet
        self.receipt_dir = receipt_dir
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True

    def run(self):
        try:
            all_successful = True
            payment_log = read_payment_log()
            pay_id_log = payment_id_log()
            today_str = datetime.now().strftime("%Y-%m-%d")
            
            for idx, row in enumerate(self.valid_data_sheet[1:]):
                with open(PAY_ID_LOG, mode='r') as r:
                    payment_file_content = r.read()
                    if row[0] in payment_file_content:
                        msg = f"This payment id is already processed, please check for Success/Failure in payment_status_log.txt"
                        self.progress.emit(idx, msg, "red", [""]*6)
                        continue

                if os.path.exists(PAY_ID_LOG):
                    with open(PAY_ID_LOG, mode='a') as f:
                        from datetime import date
                        date_today = date.today()
                        f.write(f"\n{row[0]} , {date_today} \n")

                if float(row[6]) > 75000.00:
                    msg = f"Payment amount is greater then 75000"
                    self.progress.emit(idx, msg, "red", [""]*6)
                    continue

                if self._stop_requested:
                    break  # Stop execution if requested

                consumer_id = str(row[2])
                already_done = False
                today_str = datetime.now().strftime("%Y-%m-%d")

                # --- Check log for this consumer and date ---
                otp_status_log = extract_otp_status_from_log(consumer_id, today_str)
                status_log = None
                if otp_status_log is not None:
                    with open(PAYMENT_LOG_FILE, "r", encoding="utf-8") as f:
                        for line in reversed(f.readlines()):
                            if f"Consumer Id : {consumer_id}" in line and f"Date: {today_str}" in line:
                                parts = line.split(",")
                                for part in parts:
                                    if "Status:" in part and "OTP Status" not in part:
                                        status_log = part.split(":", 1)[1].strip()
                                break

                # --- Skip execution and show message if needed ---
                if otp_status_log == "Success" and status_log == "Failure":
                    msg = f"Please check if any amount is debited previously for {consumer_id}"
                    self.progress.emit(idx, msg, "red", [""]*6)
                    continue

                elif otp_status_log == "Success" and status_log == "Success":
                    msg = f"All payments have been processed successfully!"
                    self.progress.emit(idx, msg, "green", [""]*6)
                    continue

                # --- Otherwise, proceed with payment execution ---
                self.progress.emit(idx, f"Processing Consumer ID: {consumer_id}", "blue", [])
                # Payment processing
                if row[1] == 'APDCL':
                    status, msg, excel_val = pay_apdcl([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'APDCL_prepaid':
                    status, msg, excel_val = apdcl_prepaid_pay([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'DGVCL':
                    status, msg, excel_val = pay_dgvcl([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'MGVCL':
                    status, msg, excel_val = pay_mgvcl([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'PGVCL':
                    status, msg, excel_val = pay_pgvcl([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'UGVCL':
                    status, msg, excel_val = pay_ugvcl([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'BESCOM':
                    status, msg, excel_val = pay_bescom([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'GESCOM':
                    status, msg, excel_val = pay_gescom([row[2], row[5], row[6], row[7], row[8]])
                elif row[1] == 'HESCOM':
                    status, msg, excel_val = pay_hescom([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'MESCOM':
                    status, msg, excel_val = pay_mescom([row[2], row[5], row[6], row[7], row[8]])
                elif row[1] == 'WBSEDCL':
                    status, msg, excel_val = pay_wbsedcl([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'MPPKVVCL_WEST':
                    status, msg, excel_val = pay_mp_west([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'MPPKVVCL_EAST':
                    status, msg, excel_val = pay_mp_east([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'MPPKVVCL_CENTRAL':
                    status, msg, excel_val = pay_mp_central([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'SBPDCL':
                    status, msg, excel_val = sbp_payment([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'NBPDCL':
                    status, msg, excel_val = nbp_payment([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'HESCOM_RURAL':
                    status, msg, excel_val = pay_hescom_rural([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                elif row[1] == 'GESCOM_RURAL':
                    status, msg, excel_val = pay_gescom_rural([row[2], row[5], row[6], row[7], row[8]], self.receipt_dir)
                else:
                    status, msg, excel_val = 'Failure', f"Unknown DISCOM for row {idx+2}", []

                # Write to log file with OTP status if available, else default to "Failure"
                otp_status = extract_otp_status_from_log(consumer_id, today_str)
                write_payment_log(status, consumer_id, today_str, otp_status = otp_status if otp_status else None)

                color = "green" if status == 'Success' else "red"
                if status != 'Success':
                    all_successful = False
                self.progress.emit(idx, msg, color, excel_val if excel_val else [""]*6)
                time.sleep(15)
                
            self.finished.emit(all_successful)
        except Exception as e:
            self.progress.emit(idx, f"Error: {str(e)}", "red", [""]*6)
            self.error.emit(str(e), idx)

class BillPaymentApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bill Payment GUI")
        self.resize(1000, 600)
        self.valid_data_sheet = []
        self.excel_sheet_data = []
        self.last_processed_row = -1  # Track last processed row

        layout = QVBoxLayout()

        self.label = QLabel("Select Excel (.xlsx) file for validation and processing")
        layout.addWidget(self.label)

        self.table = QTableWidget()
        layout.addWidget(self.table)

        self.label2 = QLabel("No records found")
        layout.addWidget(self.label2)

        self.response_box = QTextEdit()
        self.response_box.setReadOnly(True)
        layout.addWidget(self.response_box)

        self.export_button = QPushButton("Export to excel")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_to_excel)  # Connect the export function
        layout.addWidget(self.export_button)

        self.payment_button = QPushButton("Execute Payment")
        self.payment_button.setEnabled(False)
        self.payment_button.clicked.connect(self.exec_payment)
        layout.addWidget(self.payment_button)

        self.stop_button = QPushButton("Stop Payment")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_payment)
        layout.addWidget(self.stop_button)

        self.button = QPushButton("Load Excel File")
        self.button.clicked.connect(self.load_excel)
        layout.addWidget(self.button)

        self.setLayout(layout)

        # Create the receipts directory ONCE per app session
        self.receipt_dir = get_unique_receipt_dir()

    def reset_app(self):
        self.valid_data_sheet = []
        self.excel_sheet_data = []
        self.table.clear()
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.label.setText("Select Excel (.xlsx) file for validation and processing")
        self.label2.setText("No records found")
        self.response_box.clear()
        self.export_button.setEnabled(False)
        self.payment_button.setEnabled(False)

    def load_excel(self):
        try:
            file_name, _ = QFileDialog.getOpenFileName(self, "Open Excel File", "", "Excel Files (*.xlsx)")
            if not file_name:
                return

            df = pd.read_excel(file_name)
            total_rows = len(df)

            valid, message, valid_data, failed_rows, log = validate_data(file_name)
            self.response_box.clear()

            if not valid:
                self.response_box.setStyleSheet("color: red;")
                self.response_box.setText("❌ Validation Failed:\n" + message + "\n\n" + "\n".join(log))
                QMessageBox.critical(self, "Validation Error", message)
                self.populate_table([], failed_rows)
                return

            self.valid_data_sheet = valid_data

            # Show green if all validations passed
            self.response_box.setStyleSheet("color: green;")
            self.response_box.setText("✅ " + message + "\n\n" + "\n".join(log))
            self.label.setText("File loaded and validated: " + file_name)
            self.label2.setText("Total number of records : " + str(total_rows) + "   Number of valid records: " + str(len(valid_data) - 1))
            self.populate_table(valid_data[1:], failed_rows, valid_data[0])
            if valid_data:
                self.payment_button.setEnabled(True)
        except Exception as e:
            self.show_error_no_reset(f"Error loading Excel file:\n{str(e)}")

    def exec_payment(self):
        try:
            if self.last_processed_row == -1:
                self.response_box.clear()
            self.payment_button.setEnabled(False)
            self.export_button.setEnabled(False)
            self.stop_button.setEnabled(True)
            self.worker = PaymentWorker(self.valid_data_sheet, self.receipt_dir)
            self.worker.progress.connect(self.append_response_and_table)
            self.worker.finished.connect(self.on_payment_finished)
            self.worker.error.connect(self.on_payment_error)
            self.worker.start()
        except Exception as e:
            self.show_error_no_reset(f"Error during payment execution:\n{str(e)}")

    def stop_payment(self):
        if hasattr(self, 'worker') and self.worker.isRunning():
            self.worker.stop()
            self.stop_button.setEnabled(False)
            self.payment_button.setEnabled(True)
            self.export_button.setEnabled(True)
            self.response_box.append("⚠️ Payment execution stopped by user.")

    def on_payment_finished(self):
        self.payment_button.setEnabled(True)
        self.export_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.last_processed_row = -1
        # Check if all rows in table with Status/Message column have green background
        all_successful = True
        base_col = self.table.columnCount() - 6  # Status/Message column
        for row in range(self.table.rowCount()):
            item = self.table.item(row, base_col)
            if item and item.background().color().name() != "#c8e6c9":  # Not green
                all_successful = False
                break
        
        if all_successful:
            QMessageBox.information(self, "Complete", "All payments have been processed successfully!")
            # --- Delete receipt_dir if it is empty ---
            if self.receipt_dir and os.path.isdir(self.receipt_dir) and not os.listdir(self.receipt_dir):
                try:
                    os.rmdir(self.receipt_dir)
                except Exception as e:
                    # Optionally log or show error, but ignore for now
                    pass
        else:
            QMessageBox.warning(self, "Complete", "Payment processing finished with some failures. Please check the status column for details.")

    def on_payment_error(self, error_msg, last_row):
        self.last_processed_row = last_row
        self.payment_button.setEnabled(True)
        self.export_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.show_error_no_reset(
            f"Error during payment execution at row {last_row + 2}:\n{error_msg}\n\nYou can export current progress or continue processing from the next row."
        )
        # --- Delete receipt_dir if it is empty ---
        if self.receipt_dir and os.path.isdir(self.receipt_dir) and not os.listdir(self.receipt_dir):
            try:
                os.rmdir(self.receipt_dir)
            except Exception:
                pass

    def append_response_and_table(self, row_index, msg, color, excel_val):
        clean_msg = msg.replace('✅', '').replace('❌', '').strip()
        current_text = self.response_box.toPlainText()
        new_text = f"{current_text}{msg}\n\n"
        self.response_box.setStyleSheet(f"color: {color};")
        self.response_box.setPlainText(new_text)
        self.response_box.verticalScrollBar().setValue(self.response_box.verticalScrollBar().maximum())
        base_col = self.table.columnCount() - 7  # Status/Message + 6 new columns

        values = [clean_msg]
        if excel_val and len(excel_val) >= 6:
            values.extend(excel_val[:5])
            values.append(excel_val[-1])  # Merchant Name as last value
        else:
            values.extend(excel_val if excel_val else [])
            while len(values) < 7:
                values.append("")

        for i in range(7):
            val_item = QTableWidgetItem(str(values[i]))  # Ensure value is a string
            val_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            if i == 0:
                if color == "green":
                    val_item.setBackground(QColor("#c8e6c9"))
                elif color == "red":
                    val_item.setBackground(QColor("#ffcdd2"))
                elif color == "blue":
                    val_item.setBackground(QColor("#bbdefb"))
            self.table.setItem(row_index, base_col + i, val_item)
        self.table.resizeRowToContents(row_index)
        self.table.horizontalHeader().setStretchLastSection(True)

    def export_to_excel(self):
        try:
            row_count = self.table.rowCount()
            col_count = self.table.columnCount()
            display_map = {
                "payment_id": "Payment Id",
                "discom": "Discom",
                "consumer": "Consumer",
                "billdate": "Bill Date",
                "duedate": "Due Date",
                "name": "Name",
                "amount": "Amount",
                "card": "Card",
                "mobile": "Mobile"
            }
            headers = [self.table.horizontalHeaderItem(i).text() for i in range(col_count)]
            headers = [display_map.get(h.lower().replace(" ", "_"), h) for h in headers]
            data = []
            for row in range(row_count):
                row_data = []
                for col in range(col_count):
                    item = self.table.item(row, col)
                    row_data.append(item.text() if item else "")
                data.append(row_data)
            df = pd.DataFrame(data, columns=headers)
            file_path, _ = QFileDialog.getSaveFileName(self, "Save Excel File", "", "Excel Files (*.xlsx)")
            if file_path:
                if not file_path.endswith('.xlsx'):
                    file_path += '.xlsx'
                df.to_excel(file_path, index=False)
                QMessageBox.information(self, "Export Successful", f"Table exported to {file_path}")
        except Exception as e:
            self.show_error_no_reset(f"Error exporting to Excel:\n{str(e)}")

    def show_error_no_reset(self, error_message):
        QMessageBox.critical(self, "Error", error_message)

    def populate_table(self, valid_rows, failed_rows, header=None):
        extra_cols = ["Status/Message", "Date", "Payment Status", "Transaction No", "Reference Number", "Amount Paid", "Merchant Name"]
        display_map = {
            "payment_id": "Payment Id",
            "discom": "Discom",
            "consumer": "Consumer",
            "billdate": "Bill Date",
            "duedate": "Due Date",
            "name": "Name",
            "amount": "Amount",
            "card": "Card",
            "mobile": "Mobile"
        }
        if header:
            header = [display_map.get(col.lower(), col.capitalize()) for col in header]
            for col in extra_cols:
                if col not in header:
                    header = header + [col]
        all_rows = valid_rows + [row for row, _ in failed_rows]
        self.table.setRowCount(len(all_rows))
        if header:
            self.table.setColumnCount(len(header))
            self.table.setHorizontalHeaderLabels(header)

        for i, row in enumerate(all_rows):
            for j, item in enumerate(row):
                cell = QTableWidgetItem(str(item))
                if i >= len(valid_rows):  # Highlight failed rows
                    cell.setBackground(QColor("#ffcdd2"))  # Light red
                self.table.setItem(i, j, cell)
            for k in range(len(extra_cols)):
                msg_item = QTableWidgetItem("")
                msg_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                msg_item.setFlags(msg_item.flags() | Qt.ItemIsEditable)
                self.table.setItem(i, len(row) + k, msg_item)
            self.table.setRowHeight(i, 40)
        self.table.horizontalHeader().setStretchLastSection(True)

def get_unique_receipt_dir(base_name="receipts"):
    i = 0
    dir_name = base_name
    while os.path.exists(dir_name):
        i += 1
        dir_name = f"{base_name}_{i}"
    os.makedirs(dir_name)
    return dir_name

def get_last_log_for_consumer(consumer_id):
    if not os.path.exists(PAYMENT_LOG_FILE):
        return None
    with open(PAYMENT_LOG_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()
    for line in reversed(lines):
        if f"Consumer Id : {consumer_id}" in line:
            return line.strip()
    return None

# Fetch otp_status from PAYMENT_LOG_FILE if present for this consumer_id and date
def extract_otp_status_from_log(consumer_id, date):
    if not os.path.exists(PAYMENT_LOG_FILE):
        return None
    with open(PAYMENT_LOG_FILE, "r", encoding="utf-8") as f:
        for line in reversed(f.readlines()):
            if f"Consumer Id : {consumer_id}" in line and f"Date: {date}" in line:
                # Example line: OTP Status: Success ,Status: Failure , Consumer Id : 103739353, Date: 2025-08-09
                parts = line.split(",")
                for part in parts:
                    if "OTP Status:" in part:
                        return part.split(":", 1)[1].strip()
    return None

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BillPaymentApp()
    window.show()
    sys.exit(app.exec_())