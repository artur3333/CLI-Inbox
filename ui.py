import email.utils
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.rule import Rule

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.widgets import TextArea
from prompt_toolkit.layout import Layout
from prompt_toolkit.styles import Style
from prompt_toolkit.application import Application

from utils import format_date, truncate

console = Console()


def print_inbox(emails):
    table = Table(show_header=True, header_style="bold cyan", expand=True, padding=(0, 1))

    table.add_column("ID", style="dim", width=4, justify="right")
    table.add_column("From", ratio=1, overflow="ellipsis")
    table.add_column("Subject", ratio=3, overflow="ellipsis")
    table.add_column("Date", width=7, justify="right", style="dim")

    for mail in emails:
        from_header = mail["from"]
        if "<" in from_header:
            from_header = from_header.split("<")[0].strip().strip('"')
        
        from_header = truncate(from_header, 23)

        subject_header = mail["subject"] or ""
        subject_header = truncate(subject_header, 60)

        date_header = format_date(mail["date"])

        table.add_row(mail["id"], from_header, subject_header, date_header)

    console.print(Panel(table, title="Inbox", border_style="red"))


def print_email(mail):
    from_header = f"From: {mail['from']}\n"
    to_header = f"To: {mail['to']}\n"
    id_header = f"ID: {mail['id']}\n\n"
    date_header = f"Date: {mail['date']}\n"
    subject_header = f"Subject: {mail['subject']}"

    console.print(Panel(from_header + to_header + id_header + date_header + subject_header, border_style="cyan"))

    mail_body = mail["body"]
    if mail_body:
        console.print(Panel(mail_body, border_style="green"))
    else:
        console.print(Panel("[italic dim]sybau[/]", border_style="green"))

    console.print("\n")


def compose_editor(to="", subject=""):
    console.print(Rule("New Email", style="cyan"))
    console.print()

    try:
        if to:
            console.print(f"To: {to}")

        else:
            to = console.input("To: ")
            if not to:
                console.print("[red]Recipient email is required.[/]")
                return None, None, None
            
        if subject:
            console.print(f"Subject: {subject}")
        
        else: 
            subject = console.input("Subject: ")

    except KeyboardInterrupt:
        console.print("\n[red]Email composition cancelled.[/]")
        return None, None, None

    console.print()
    console.print(Rule(style="dim"))
    console.print("  [dim]Ctrl+S[/dim] [cyan]send[/cyan]    [dim]Ctrl+C[/dim] [cyan]cancel[/cyan]    [dim]Arrow keys[/dim] [cyan]move cursor[/cyan]")
    console.print(Rule(style="dim"))
    console.print()

    text = ""
    result = {"body": None, "cancelled": False}

    body_area = TextArea(
        text=text,
        multiline=True,
        scrollbar=True,
        focus_on_click=True,
        wrap_lines=True,
        )
    
    body_area.buffer.cursor_position = 0

    keys = KeyBindings()

    @keys.add("c-s")
    def send_email(event):
        result["body"] = body_area.text
        event.app.exit()

    @keys.add("c-c")
    def cancel_email(event):
        result["cancelled"] = True
        event.app.exit()


    style = Style.from_dict({
        "textarea": "bg:#1a1a1a #ffffff",
        "textarea focused": "bg:#1a1a1a #ffffff",
    })

    layout = Layout(body_area)

    app = Application(
        layout=layout,
        key_bindings=keys,
        style=style,
        mouse_support=True
    )
    
    app.run()

    if result["cancelled"]:
        console.print("\n[red]Cancelled.[/]")
        return None, None, None
    
    body = result["body"]

    return to, subject, body


def confirm_send(to, subject, body):
    console.print()
    console.print(Panel(
        f"To: {to}\nSubject: {subject}\n\n{body}",
        title="Confirm Send",
        border_style="green"
    ))
    
    answer = console.input("Send this email? ([green]Y[/]/[red]n[/]): ").strip().lower()
    
    if answer == "y" or answer == "":
        return True
    else:
        return False
