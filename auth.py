import getpass
import keyring

def load_account():
    account = keyring.get_password("CLI-Inbox", "email")
    if not account:
        return None
    
    return account    


def setup_account():
    print("No account found. Please set up your Gmail account.")
    print("Note: You need a Gmail App Password, not your regular password. Get one here: https://myaccount.google.com/apppasswords")

    email = input("Email: ").strip()
    password = getpass.getpass("App Password: ")

    keyring.set_password("CLI-Inbox", "email", email)
    keyring.set_password("CLI-Inbox", f"{email}:password", password)

    return email, password


def get_password(email):
    password = keyring.get_password("CLI-Inbox", f"{email}:password")

    return password
