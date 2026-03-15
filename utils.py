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
    now = datetime.now(parsed.tzinfo)

    if parsed.date() == now.date():
        return parsed.strftime("%H:%M")

    return parsed.strftime("%b-%d")


def get_download_folder():
    home = os.path.expanduser("~/Downloads") # TODO: next with settings
    
    return home
