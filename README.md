# ROS 2 Vision, Hearing and AI Voice Assistant

## Authors
- Nadia Kamga Merleu
- Khalid

## Project Overview

This project was developed for CST8504 using ROS 2 Humble
and Ubuntu 22.04.

The project integrates computer vision, gesture-based
motion control, speech recognition, text-to-speech,
and artificial intelligence.

## Assignment 2 - Computer Vision and Motion Control

Assignment 2 focuses on controlling Turtlesim and the
Create 3 robot using hand gestures.

The system uses ROS 2 publishers, subscribers, custom
messages, parameters, and motion commands.

## Assignment 3 - ROS 2 Hearing and Speaking

Assignment 3 extends the system with hearing and
speaking capabilities.

The system records human speech, converts audio into
text using Whisper, and produces spoken responses.

Two operating modes are available:

- Echo mode: repeats recognized speech.
- LLM mode: generates intelligent responses using
  a locally deployed language model.

## ROS 2 Packages

| Package | Responsibility |
|---|---|
| aisd_msgs | Custom ROS 2 interfaces |
| aisd_vision | Computer vision and gesture recognition |
| aisd_motion | Motion and gesture-based control |
| aisd_hearing | Audio recording, transcription and AI integration |
| aisd_speaking | Text-to-speech service |

## System Architecture

```mermaid
flowchart TD
    A[Microphone] --> B[Recording Publisher]
    B -->|/recording| C[Words Publisher - Whisper]
    C -->|/words| D{Operating Mode}
    D -->|Echo| E[Speak Client]
    D -->|LLM| F[LLM Client - Ollama Qwen]
    E --> G[Speaking Service]
    F --> G
    G --> H[Audio Output]
    G -. Pause and Resume .-> B
```

## Technologies Used

- ROS 2 Humble
- Ubuntu 22.04
- Python 3.10
- PyAudio
- OpenAI Whisper
- gTTS
- PyDub
- FFmpeg
- ALSA and aplay
- Ollama
- Qwen 2.5:0.5b
- Git and GitHub

## Installation

Install the required system dependencies:

```bash
sudo apt update
sudo apt install -y ffmpeg portaudio19-dev \
    python3-pip python3-dev alsa-utils
```

Install the Python dependencies:

```bash
python3 -m pip install --user \
    openai-whisper pyaudio pydub gTTS requests
```

Install Ollama if it is not already installed.

Download the language model:

```bash
ollama pull qwen2.5:0.5b
```

Verify the model:

```bash
ollama list
```

## Build the ROS 2 Workspace

```bash
cd ~/ros2_ws

source /opt/ros/humble/setup.bash

rosdep install -i --from-path src \
    --rosdistro humble -y

colcon build

source install/setup.bash
```

## Running the System

### Mode 1 - Echo Mode

This mode demonstrates the original hearing and
speaking functionality.

```bash
ros2 launch aisd_hearing \
    voice_assistant.launch.py mode:=echo
```

Example:

User: Hello, can you hear me?

System: I heard: Hello, can you hear me?

### Mode 2 - AI Voice Assistant (Bonus)

This mode uses Ollama and Qwen to generate intelligent
responses to spoken questions.

Ensure that the Ollama server is running.

```bash
ros2 launch aisd_hearing \
    voice_assistant.launch.py mode:=llm
```

Example:

User: What is artificial intelligence?

System: Artificial intelligence refers to the ability
of machines to perform tasks that normally require
human intelligence.

Stop the current mode using Ctrl+C before starting
another mode.

## ROS 2 Communication

| Interface | Type | Purpose |
|---|---|---|
| /recording | Topic | Publishes recorded audio file paths |
| /words | Topic | Publishes recognized speech |
| /speak | Service | Converts requested text into speech |

## Technical Improvements

The following improvements were implemented during
development:

- Microphone device selection.
- Audio sensitivity adjustment.
- Filtering of unreliable speech recognition results.
- Asynchronous ROS 2 service requests.
- Prevention of repeated audio feedback.
- Microphone pause and resume during speech playback.
- Local LLM integration using the Ollama API.
- Memory optimization for limited hardware resources.
- A unified launch file supporting two operating modes.

## Audio Feedback Prevention

Initially, the microphone captured the system's own
spoken responses, creating a continuous feedback loop.

To resolve this issue, the speaking service requests
the recording node to pause before audio playback.

After playback, the microphone resumes listening.

This allows the system to distinguish listening and
speaking phases more effectively.

## Testing and Validation

The following functionalities were successfully tested:

- Microphone recording.
- Whisper speech recognition.
- ROS 2 topic communication.
- ROS 2 service communication.
- Text-to-speech playback.
- Echo mode.
- Ollama API communication.
- AI-generated spoken responses.
- Microphone pause and resume.
- Dual-mode launch execution.

Useful verification commands:

```bash
ros2 node list
ros2 topic list
ros2 service list
ros2 topic echo /words
```

## Challenges and Solutions

| Challenge | Solution |
|---|---|
| Missing Python dependencies | Installed required packages |
| Python dependency conflicts | Resolved incompatible dependencies |
| Invalid package.xml | Corrected XML structure |
| Audio playback errors | Used ALSA aplay |
| Speech recognition errors | Adjusted recording and filtering |
| Continuous audio feedback | Implemented microphone pause and resume |
| Limited RAM | Used a lightweight LLM and configured swap |
| Package discovery issues | Corrected package configuration and rebuilt |
| Multiple terminal requirements | Implemented a unified launch file |

## Limitations

- Whisper transcription accuracy depends on audio quality.
- Background noise may affect speech recognition.
- Qwen 2.5:0.5b may produce inaccurate answers.
- CPU-based inference introduces response latency.
- gTTS requires an internet connection.
- The microphone and playback device settings may need
  adjustment on different computers.

## Conclusion

This project demonstrates the integration of ROS 2,
computer vision, motion control, speech recognition,
text-to-speech, and generative artificial intelligence.

The final voice assistant supports both basic speech
repetition and intelligent conversational responses,
demonstrating a modular ROS 2 architecture.
