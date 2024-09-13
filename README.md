<div align="center" id="top">
  <a href="https://github.com/robelasefa/ttsbot">
    <img src="assets/logo.png" alt="ttsbot Logo" width="180" height="180">
  </a>
  <p>
    Telegram Job Notification Bot for Temaribet Tutoring Services (TTS)
  </p>
  <br>
  [![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)((https://www.python.org/))]
  [![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
</div>

<details>
  <summary>Table of Contents</summary>
  <ol>
    <li><a href="#about-this-project">About this Project</a></li>
    <li><a href="#installation">Installation</a></li>
    <li><a href="#file-structure">File Structure</a></li>
    <li><a href="#usage">Usage</a></li>
    <li><a href="#bot-functionalities">Bot Functionalities</a></li>
    <li><a href="#supported-commands">Supported Commands</a></li>
    <li><a href="#contributing">Contributing</a></li>
    <li><a href="#license">License</a></li>
  </ol>
</details>

## About this Project

`ttsbot` is a Python-based Telegram bot designed to streamline job notifications for Temaribet Tutoring Services (TTS). It continuously monitors a designated Telegram channel for new job postings and automatically sends Telegram and SMS alerts to relevant tutors who have previously applied with TTS. This automates the notification process, ensuring timely updates reach qualified tutors without manual intervention.

## Installation

1. Clone this repository.
2. Install required dependencies.

```sh
 pip install -r requirements.txt
```

## File Structure

- `bot/main.py`: This is the main script that starts the bot. It initializes the bot and brings everything together.
- `bot/`: This folder contains all the different parts that make up the bot's functionality.
  - `callbacks/`: This folder houses modules that handle various functionalities triggered by user interactions or bot events. These functionalities may not directly involve user commands but are essential for the bot's operation.
  - `clients/`: This folder contains files that handle bot interactions with external clients.
  - `config.py`: This file contains environment variables.
  - `utils/`: This folder contains utility functions that provide general purpose helper functionality used throughout the bot's code.

## Usage

1. **Set Credentials**: Create a `.env` file in the root directory and store your Telegram bot token and other sensitive credentials securely.
2. **Run the Bot**: Start the bot using:

```sh
python bot/main.py
```

## Bot Functionalities

- **Monitors Telegram Channel:** Continuously monitors a designated Telegram channel for new job postings.
- **Parses Job Postings:** Extracts relevant details from new job postings.
- **Matches Tutors with Jobs (To be implemented):** Identifies tutors whose location, tutoring grade level and gender align with the job requirements.
- **SMS Notification (To be implemented):** Sends automated SMS alerts to matching tutors with job details.
- **Allows User Registration:** Enables tutors to register with the bot, associating their Telegram account with their tutor profile. This facilitates receiving job notifications and potentially managing preferences in the future.

## Supported Commands

`ttsbot` currently supports the following commands:

| Command                    | Description                                              |
| -------------------------- | -------------------------------------------------------- |
| `/start`                   | Initiates the bot and provides a welcome message.        |
| `/register`                | Allows users to register with the bot.                   |
| `/profile`                 | Allows tutors to view their profile information.         |
| `/settings`                | Enables tutors to manage their settings and preferences. |
| `/help`                    | Provides users with information on using the bot.        |
| `/admin` (For admins only) | Grants access to administrative functionalities.         |

## Contributing

We welcome contributions from the community! If you have bug fixes, improvements, or new features, feel free to submit a pull request.

Here's a brief overview:

- Fork the repository.
- Create a new branch for your changes.
- Implement your changes and add unit tests if applicable.
- Follow consistent coding style.
- Submit a pull request with a clear description of your changes.

## License

This project is licensed under the MIT License - see the **[LICENSE.md](https://github.com/robelasefa/bot/blob/main/LICENSE)** file for details.

<div align="right">
  <b><a href="#top">↥ Back To Top</a></b>
</div>
