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
    inbox            -> Fetch and display emails in the inbox
    view <email_id>  -> View the full content of an email by its ID
    write            -> Compose and send a new email
    reply <email_id> -> Reply to an email by its ID
    label <label>    -> Switch to a different label
    search <query>   -> Search emails
    help             -> Show this help message
    exit, quit       -> Exit the application
""")


connection = None

current_emails = []

current_labels = []
current_label = "INBOX"


def load_inbox():
    global current_emails
    
    print_info("Fetching emails...")
    current_emails = mail.get_inbox(connection, current_label)
    
    ui.print_inbox(current_emails, current_label, current_labels)


def parse_command(input_command):
    parts = input_command.strip().split()

    if not parts:
        return None, None
    
    command = parts[0].lower()
    args = parts[1:]

    return command, args


def execute_command(command, args):
    global current_labels
    global current_label
    global current_emails
    
    if command == "exit" or command == "quit":
        clear()
        print_info("Goodbye!")
        return False


    elif command == "help":
        clear()
        help_message()


    elif command == "inbox":
        clear()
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
            clear()

            email_data = mail.get_email(connection, str(email_id), current_label)

            if email_data is None:
                print_error(f"Email with ID {email_id} not found.")
                return True
            
            mail.mark_as_read(connection, str(email_id), current_label)

            ui.print_email(email_data)

        except Exception as e:
            print_error(f"Error email: {str(e)}")


    # elif command == "labels":
    #     clear()

    #     labels = mail.get_labels(connection)
    #     ui.print_labels(labels)

    
    elif command == "label":
        if len(args) < 1:
            print_error("Usage: label <label>")
            return True
        
        label_name = " ".join(args)

        clear()

        if label_name.isdigit():
            index = int(label_name) - 1

            if index >= 0 and index < len(current_labels):
                current_label = current_labels[index]["name"]
            else:
                print_error("Invalid label")
                return True
            
        else:
            label_name = " ".join(args)

            for la in current_labels:
                if la["display"].lower() == label_name.lower():
                    current_label = la["name"]
                    break

        load_inbox()


    elif command == "write":
        clear()
        
        to, subject, body = ui.compose_editor()

        if to is None:
            clear()
            load_inbox()
            return True
        
        clear()

        confirm = ui.confirm_send(to, subject, body)
        if not confirm:
            print_info("Email discarded.")

        else:
            success = mail.send_email(connection, to, subject, body)
            if success:
                print_success("Email sent!")


    elif command == "reply":
        if len(args) != 1:
            clear()
            print_error("Usage: reply <email_id>")
            return True
        
        try:
            email_id = int(args[0])
        except ValueError:
            print_error("Email ID must be a number.")
            return True
        
        try:
            clear()

            email_data = mail.get_email(connection, str(email_id), current_label)

            reply_to = email_data["from"]
            reply_subject = f"Re: {email_data['subject']}"

            to, subject, body = ui.compose_editor(to=reply_to, subject=reply_subject)
            
            if to is None:
                clear()
                load_inbox()
                return True

            clear()
            
            confirm = ui.confirm_send(to, subject, body)
            if not confirm:
                print_info("Email discarded.")

            else:
                success = mail.send_email(connection, to, subject, body, reply_to=email_data["message_id"], parents=email_data["references"] )
                if success:
                    print_success("Email sent!")

        except Exception as e:
            print_error(f"Error replying to email: {str(e)}")


    elif command == "search":
        if len(args) < 1:
            print_error("Usage: search <query>")
            return True
        
        query = " ".join(args)
        
        clear()
        print_info(f"Searching for '{query}'...")

        try:
            results = mail.search_emails(connection, query, current_label)

            current_emails = results
            ui.print_search_inbox(results, query, current_label, current_labels)

        except Exception as e:
            print_error(f"Error searching emails: {str(e)}")
        

    else:
        print_error(f"Unknown command: {command}")
    
    return True


def main():
    global connection
    global current_labels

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
    
    current_labels = mail.get_labels(connection)
    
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
