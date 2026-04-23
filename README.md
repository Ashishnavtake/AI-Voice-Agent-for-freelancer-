# AI Voice Onboarding Agent for Freelancers & Agencies

Phase 1 to Phase 7 MVP using FastAPI + Twilio + OpenAI.

## What is built so far

- Creates a clean FastAPI backend structure
- Accepts lead details through an API
- Triggers an outbound Twilio call
- Plays a dynamic TwiML voice flow
- Captures spoken responses using Twilio `Gather`
- Sends conversation context to the LLM
- Maintains in-memory conversation memory by `CallSid`
- Gradually fills lead qualification details
- Uses dedicated STT and TTS service layers
- Keeps provider configuration ready for Deepgram, Whisper, or ElevenLabs later
- Tracks live session state and transcript updates in memory
- Handles silence more gracefully during active calls
- Exposes conversation APIs for live inspection
- Includes a simple HTML/JS live dashboard for operators
- Supports human takeover for active calls
- Supports browser-based laptop takeover with the Twilio Voice SDK

## Project structure

```text
app/
  controllers/   # API endpoints
  core/          # Settings and shared config
  models/        # Request/response schemas
  services/      # Business logic such as Twilio, AI, STT, and TTS
  static/        # Dashboard frontend assets
  views/         # TwiML response builders
  main.py        # FastAPI entrypoint
```

## Setup

1. Create a virtual environment and install dependencies.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in your real credentials.

Current speech defaults:

- `STT_PROVIDER=twilio`
- `TTS_PROVIDER=twilio`
- `DEFAULT_LANGUAGE=en-IN`
- `DEFAULT_TWILIO_VOICE=alice`

3. Start the server.

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

4. Expose your local server publicly with ngrok or a similar tunnel.

```powershell
ngrok http 8000
```

5. Set `APP_BASE_URL` in `.env` to your public HTTPS URL.

## API endpoints

- `GET /health` - health check
- `GET /dashboard` - operator dashboard
- `POST /api/leads/call` - create an outbound call
- `POST /api/voice/outbound` - Twilio voice webhook for the first call message
- `POST /api/voice/gather` - speech capture and AI reply loop
- `POST /api/voice/status` - Twilio call status updates
- `GET /api/conversations` - list live and recent conversation sessions
- `GET /api/conversations/browser-token` - generate a browser voice token
- `GET /api/conversations/{call_sid}` - inspect one conversation transcript and state
- `POST /api/conversations/{call_sid}/takeover` - transfer a live call to a human

## Dashboard workflow

Open [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard) after starting the app.

From the dashboard you can:

- enter a lead and trigger a call
- watch recent sessions refresh automatically
- click any session to see the live transcript
- inspect requirement, budget, timeline, and interest level
- transfer an active call to your laptop browser audio
- fall back to phone transfer when needed

## Human takeover setup

Add this to your `.env`:

```env
HUMAN_TAKEOVER_NUMBER=+9198XXXXXXXX
TWILIO_API_KEY_SID=your_twilio_api_key_sid
TWILIO_API_KEY_SECRET=your_twilio_api_key_secret
TWILIO_TWIML_APP_SID=your_twiml_app_sid
BROWSER_CLIENT_IDENTITY=dashboard_operator
```

For browser takeover, the dashboard uses a Twilio Voice browser token and a browser client identity. The same screen still supports a fallback phone transfer if needed.

## Example request

```bash
curl -X POST http://127.0.0.1:8000/api/leads/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Rahul",
    "phone_number": "+9198XXXXXXXX",
    "service": "Website development",
    "company": "PixelNest"
  }'
```

## Expected call behavior

The lead receives a call and hears a natural intro followed by one question. After each reply:

- The STT service transcribes the spoken response
- The backend sends recent conversation context to the LLM
- The AI responds in a short, human-like style
- The TTS service converts the reply into playback instructions
- The system keeps asking one question at a time
- If the lead stays silent twice, the call ends politely instead of looping forever
- Once enough context is collected, the call closes politely

## Notes

- Twilio cannot reach `localhost` directly. Use a public HTTPS URL.
- Conversation memory is currently stored in memory, so it resets if the server restarts.
- Phase 3 still uses Twilio speech capture and Twilio voice output as the MVP providers, but the code is now split cleanly so we can upgrade to Deepgram, Whisper, or ElevenLabs next.
- Phase 4 adds live session inspection APIs, which will feed the dashboard in the next phase.
- The Phase 5 dashboard uses polling every few seconds for simplicity. In a later phase we can upgrade this to WebSockets for faster live updates.
- Phase 6 uses Twilio live call update plus `Dial` for human takeover. Make sure the transfer number can receive calls from your Twilio account.
- Phase 7 adds the Twilio Voice JavaScript SDK browser path. Twilio's docs say the modern SDK is installed from npm and no longer hosted on Twilio CDN, so this MVP loads the package dist bundle from UNPKG for a simple static dashboard setup. In production, bundle the SDK locally with your frontend build.
# AI-Voice-Agent-for-freelancer-
# AI-Voice-Agent-for-freelancer-
