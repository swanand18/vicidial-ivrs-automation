# IVR Voice Prompts — Recording Checklist

All prompt files go in `/var/lib/asterisk/sounds/ivr/` on the Asterisk server.
Format: `.wav` (8kHz, 16-bit, mono) or `.gsm`

---

## Welcome & Greeting

| Filename | Script |
|----------|--------|
| `welcome_greeting` | "Thank you for calling [Company Name]. Please listen carefully as our menu options have changed." |
| `goodbye` | "Thank you for calling [Company Name]. Goodbye." |
| `no_input_goodbye` | "We did not receive any input. Please call back. Thank you. Goodbye." |

---

## Main Menu Options

| Filename | Script |
|----------|--------|
| `main_menu_options` | "For Billing and Payments, press 1. For Technical Support, press 2. For Sales and New Services, press 3. For Collections and EMI, press 4. To repeat this menu, press 9. To speak with an operator, press 0." |
| `invalid_option` | "We did not recognize that option. Please try again." |
| `please_hold` | "Please hold while we connect your call to the next available representative." |
| `transferring_operator` | "Transferring you to our operator. Please hold." |

---

## After Hours

| Filename | Script |
|----------|--------|
| `after_hours_greeting` | "Thank you for calling [Company Name]. Our office is currently closed. Business hours are Monday to Saturday, 9 AM to 6 PM." |
| `after_hours_menu_options` | "To leave a callback request, press 1. For business hours information, press 2. For emergency support, press 9." |
| `business_hours_info` | "Our service center is open Monday to Saturday from 9 AM to 6 PM. Please call back during these hours." |
| `holiday_greeting` | "Thank you for calling [Company Name]. Our office is closed today due to a public holiday. We will resume operations on the next working day." |

---

## Callback

| Filename | Script |
|----------|--------|
| `callback_intro` | "We will register a callback request for you. An agent will contact you on the next working day." |
| `confirm_callback_number` | "We will call you back on the number you are calling from." |
| `press_1_confirm_press_2_enter_new` | "Press 1 to confirm, or press 2 to enter a different number." |
| `please_enter_your_number` | "Please enter your 10-digit mobile number followed by the hash key." |
| `callback_confirmed` | "Your callback request has been registered. We will contact you on the next working day during business hours. Thank you." |

---

## Blocked Caller

| Filename | Script |
|----------|--------|
| `blocked_caller_message` | "We are unable to process your call at this time. Your number has been temporarily restricted from accessing this service. If you believe this is an error, please press 0 to raise a dispute." |
| `press_0_to_dispute` | "Press 0 to dispute this restriction." |
| `dispute_acknowledgment` | "Your dispute request has been registered. Our team will review it within 24 hours. Thank you." |

---

## Emergency / Transfer

| Filename | Script |
|----------|--------|
| `emergency_transfer` | "Transferring your call to our emergency support line. Please hold." |

---

## Recording Guidelines

- **Sample rate**: 8000 Hz (8kHz)
- **Bit depth**: 16-bit
- **Channels**: Mono
- **Format**: WAV (PCM) or GSM
- **Volume**: Normalized to -3dB
- **Silence padding**: 0.3s before and after spoken content
- **Speaker**: Professional voice-over talent preferred; consistent voice across all prompts

### Convert to Asterisk-compatible format:
```bash
# Using sox (recommended)
sox input.wav -r 8000 -c 1 -e signed-integer -b 16 output.wav

# Using ffmpeg
ffmpeg -i input.mp3 -ar 8000 -ac 1 -acodec pcm_s16le output.wav
```

### Test prompt playback via Asterisk CLI:
```bash
asterisk -rx "channel originate SIP/1001 application Playback ivr/welcome_greeting"
```
