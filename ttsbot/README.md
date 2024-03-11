<div style="text-align: center;">
  <a href="https://github.com/robelasefa/ttsbot">
    <img src="assets/tts-logo.png" alt="TTS Bot Logo" width="150" height="150">
  </a>
  <hgroup>
      <h1 style="font-size: 50px;">ttsbot</h1>
      <p>
        Telegram Job Notification Bot for Temaribet Tutoring Service (TTS)
      </p>
  </hgroup>

  <p>
    <a href="https://github.com/robelasefa/ttsbot/issues">Report Bug</a> . 
    <a href="https://github.com/robelasefa/ttsbot/issues">Request Feature</a>
  </p>
</div>

<details>
  <summary>Table of Contents</summary>
  <ol>
    <li><a href="#about-this-project">About this Project</a></li>
    <li><a href="#installation">Installation</a></li>
    <li><a href="#usage">Usage</a></li>
    <li><a href="#file-structure">File Structure</a></li>
    <li><a href="#bot-functionalities">Bot Functionalities</a></li>
    <li><a href="#supported-commands">Supported Commands</a></li>
    <li><a href="#license">License</a></li>
  </ol>
</details>

## About this Project

`ttsbot` is a Python-based Telegram bot designed to streamline job notifications for Temaribet Tutoring Service (TTS). It continuously monitors a designated Telegram channel for new job postings and automatically sends SMS alerts to relevant tutors who have previously applied with TTS. This automates the notification process, ensuring timely updates reach qualified tutors without manual intervention.

## Installation

1. Clone this repository.
2. Install required dependencies.
  ```sh
   pip install -r requirements.txt
  ```

## File Structure

* `ttsbot/main.py`: This is the main script that starts the bot. It initializes the bot and brings everything together.
* `ttsbot/components/`: This folder contains all the different parts that make up the bot's functionality.
    * `callbacks/`: This folder houses modules that handle specific commands users can interact with the bot through.
    * `core/`: This folder contains core functionalities that the bot relies on to perform its core operations.  
    * `modules/`: This folder contains modules that handle specific tasks or features of the bot.
    * `utils/`: This folder contains utility functions that provide general purpose helper functionality used throughout the bot's code. 

## Usage

1. Set your Telegram bot token and other credentials in `ttsbot/config.py`.
2. Run the bot using `python ttsbot/main.py`.

## Bot Functionalities

* **Monitors Telegram Channel:** Continuously monitors a designated Telegram channel for new job postings.
* **Parses Job Postings:** Extracts relevant details from new job postings.
* **Matches Tutors with Jobs:** Identifies tutors whose skills and experience align with the job requirements (Currently not implemented. Coming soon!).
* **SMS Notification:** Sends automated SMS alerts to matching tutors with job details (Currently not implemented. Coming soon!).

## Supported Commands

The `ttsbot` currently supports the following commands:

* `/start`: Initiates the bot and provides a welcome message. 
* `/register`: Allows users to register with the bot, potentially including associating their Telegram account with their tutor profile.
* `/settings`: Enables users to manage their settings and preferences within the bot, such as notification preferences.
* `/help`: Provides users with information and instructions on how to use the bot's functionalities.

## License
This project is licensed under the MIT License - see the **[LICENSE.md](https://github.com/robelasefa/ttsbot/blob/main/LICENSE)** file for details.

<div style="text-align: right;">
  <b><a href="#">↥ Back To Top</a></b>
</div>	