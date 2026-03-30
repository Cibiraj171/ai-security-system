AI-Based Distributed Security Monitoring System

Folders:
- raspberry_pi: Raspberry Pi code and service file
- coral_dev_board: Coral AI inference server and model files
- khadas_vim3: VIM3 dashboard server and HTML template

Execution order:
1. Start coral_ai_server.py on Coral Dev Board
2. Start app.py on Khadas VIM3
3. Start auto_ai_security.py or ai-security.service on Raspberry Pi

Notes:
- Update device IP addresses before running
- Ensure all devices are connected to the same network