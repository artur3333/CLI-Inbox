import os
import sys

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