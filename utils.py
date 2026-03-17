import os
import sys
import email.utils
from datetime import datetime

def print_success(message):
    print(f"\033[92m{message}\033[0m")  # green

def print_error(message):
    print(f"\033[91m{message}\033[0m")  # red

def print_warning(message):
    print(f"\033[93m{message}\033[0m")  # yellow

def print_info(message):
    print(f"\033[94m{message}\033[0m")  # blue


def clear():
    if sys.platform == "win32":
        os.system("cls")
    else:
        os.system("clear")


def format_date(date):
    parsed = email.utils.parsedate_to_datetime(date)
    local = parsed.astimezone()
    now = datetime.now().astimezone()

    if local.date() == now.date():
        return local.strftime("%H:%M")

    return local.strftime("%b-%d")


def get_download_folder():
    home = os.path.join(os.path.expanduser("~"), "Downloads")
    
    return home
