import win32api
import win32print


def print_pdf(pdf_path: str, printer_name: str) -> bool:
    try:
        printer = printer_name or win32print.GetDefaultPrinter()
        win32api.ShellExecute(0, "printto", pdf_path, f'"{printer}"', ".", 0)
        return True
    except Exception:
        return False
