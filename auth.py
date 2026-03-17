import getpass
import keyring

def load_account():
    active = keyring.get_password("CLI-Inbox", "active") or ""
    if not active:
        return None
    
    return active


def setup_account():
    print("No account found. Please set up your Gmail account.")
    print("Note: You need a Gmail App Password, not your regular password. Get one here: https://myaccount.google.com/apppasswords")

    email = input("Email: ").strip()
    password = getpass.getpass("App Password: ")

    accounts = keyring.get_password("CLI-Inbox", "accounts") or ""
    accounts_list = []
    for account in accounts.split(","):
        if account:
            accounts_list.append(account)

    if email not in accounts_list:
        accounts_list.append(email)
    
    keyring.set_password("CLI-Inbox", "accounts", ",".join(accounts_list))
    keyring.set_password("CLI-Inbox", f"{email}:password", password)
    keyring.set_password("CLI-Inbox", "active", email)

    return email, password


def add_account():
    print("Add a new Gmail account.")
    print("Note: You need a Gmail App Password, not your regular password. Get one here: https://myaccount.google.com/apppasswords")

    email = input("Email: ").strip()
    if email in list_accounts():
        print("Account already added.")
        return None, None
    
    password = getpass.getpass("App Password: ")

    accounts = keyring.get_password("CLI-Inbox", "accounts") or ""
    accounts_list = []
    for account in accounts.split(","):
        if account:
            accounts_list.append(account)

    if email not in accounts_list:
        accounts_list.append(email)


    keyring.set_password("CLI-Inbox", f"{email}:password", password)
    keyring.set_password("CLI-Inbox", "accounts", ",".join(accounts_list))
    
    return email, password


def remove_account(email):
    accounts = keyring.get_password("CLI-Inbox", "accounts") or ""
    accounts_list = []
    for account in accounts.split(","):
        if account:
            accounts_list.append(account)

    if email not in accounts_list:
        return False
    
    accounts_list.remove(email)

    keyring.set_password("CLI-Inbox", "accounts", ",".join(accounts_list))

    keyring.delete_password("CLI-Inbox", f"{email}:password")
    active = keyring.get_password("CLI-Inbox", "active")
    if active == email:
        if accounts_list:
            keyring.set_password("CLI-Inbox", "active", accounts_list[0])
        else:
            keyring.delete_password("CLI-Inbox", "active")

    return True


def get_password(email):
    password = keyring.get_password("CLI-Inbox", f"{email}:password")

    return password

def list_accounts():
    accounts = keyring.get_password("CLI-Inbox", "accounts") or ""
    account_list = []
    for account in accounts.split(","):
        if account:
            account_list.append(account)

    return account_list


def active(email):
    if email not in list_accounts():
        return False
    keyring.set_password("CLI-Inbox", "active", email)
    return True
