import sys
import os
import getpass

import auth
import mail
import ui
import utils
from utils import print_info, print_error, print_success, clear


def help_message():
    print("""
Available commands:
    inbox           -> Fetch and display emails in the inbox
    help            -> Show this help message
    view <email_id> -> View the full content of an email by its ID
    exit, quit      -> Exit the application
""")


connection = None
current_emails = []

def load_inbox():
    global current_emails
    
    print_info("Fetching emails...")
    current_emails = mail.get_inbox(connection)
    
    ui.print_inbox(current_emails)


def parse_command(input_command):
    parts = input_command.strip().split()

    if not parts:
        return None, None
    
    command = parts[0].lower()
    args = parts[1:]

    return command, args


def execute_command(command, args):
    if command == "exit" or command == "quit":
        print_info("Goodbye!")
        return False
    
    elif command == "help":
        help_message()

    elif command == "inbox":
        load_inbox()

    elif command == "view":
        if len(args) != 1:
            print_error("Usage: view <email_id>")
            return True
        
        try:
            email_id = int(args[0])

        except ValueError:
            print_error("Email ID must be a number.")
            return True
        
        try:
            email_data = mail.get_email(connection, str(email_id))

            ui.print_email(email_data)

        except Exception as e:
            print_error(f"Error email: {str(e)}")

    else:
        print_error(f"Unknown command: {command}")
    
    return True


def main():
    global connection

    clear()

    account = auth.load_account()
    if not account:
        email, password = auth.setup_account()
        account = email
        
        print_success(f"Account {email} saved to keychain.")
    
    else:
        password = auth.get_password(account)

    try:
        connection = mail.connect(account, password)
        print_success("Connected")
    
    except Exception as e:
        print_error(f"Failed to connect: {str(e)}")
        return
    
    load_inbox()

    running = True
    while running:
        try:
            prompt = "\n> "
            
            command = input(prompt).strip()
            if not command:
                continue
            
            command, args = parse_command(command)

            if command:
                running = execute_command(command, args)
            
        except KeyboardInterrupt:
            print("\n")
            print_info("Use 'exit' or 'quit' to exit.")

        except Exception as e:
            print_error(f"Error: {str(e)}")

    
    if connection:
        mail.disconnect(connection)
        

if __name__ == "__main__":
    main()
