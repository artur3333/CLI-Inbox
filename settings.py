import json
import os

settings_file = os.path.expanduser("~/.cli_inbox_settings.json")

default_settings = {
    "emails_per_page": 20,
    "download_folder": os.path.join(os.path.expanduser("~"), "Downloads"),
    "signature": ""
}


def load_settings():
    if not os.path.exists(settings_file):
        save_settings(default_settings)
        with open(settings_file, "r") as file:
            return json.load(file)
        
    with open(settings_file, "r") as file:
        return json.load(file)


def save_settings(settings):
    with open(settings_file, "w") as file:
        json.dump(settings, file, indent=4)
