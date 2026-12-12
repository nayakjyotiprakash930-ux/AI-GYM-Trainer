# AI Gym Coach

AI Gym Coach contains a Streamlit workout-coaching application and a separate static landing page. Both live in this repository; they can be developed and deployed independently.

## Project structure

```text
AI-Gym-Trainer/
├── LandingPage/                 # Standalone HTML, CSS, JavaScript site and media
├── Main-App/                    # Streamlit application
│   ├── main.py                  # Streamlit entry point
│   ├── requirements.txt         # Python dependencies
│   ├── packages.txt             # Existing app-level Linux package list
│   ├── core/, detectors/        # Exercise logic
│   ├── services/                # App services
│   ├── ml_models/               # Pose model
│   └── static/, tutorial-info/  # App assets and tutorial material
├── packages.txt                 # Linux packages detected by Streamlit Community Cloud
├── .gitignore
└── README.md
```

## Requirements

- Python 3.11 is recommended for local use and Streamlit Community Cloud.
- Git.
- A Groq API key for the AI coaching feature; the rest of the app can be explored without publishing a key.

## Run the Streamlit app locally

From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r Main-App\requirements.txt
Set-Location Main-App
streamlit run main.py
```

To enable AI coaching locally, set `GROQ_API_KEY` in your environment or put it in `Main-App/.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your-key"
```

The secrets file is ignored by Git. Never commit API keys, passwords, or other credentials. Use the Streamlit Community Cloud app's **Secrets** settings for deployed credentials.

## Run the landing page locally

The landing page is plain static HTML/CSS/JavaScript and has no package installation step. In a separate PowerShell terminal:

```powershell
Set-Location LandingPage
python -m http.server 8000
```

Open <http://localhost:8000>. Update `STREAMLIT_APP_URL` near the top of `LandingPage/script.js` to change the destination of the landing page's app buttons.

## Deploy

### Streamlit Community Cloud

1. Push this repository to GitHub after reviewing the staged files and confirming no sensitive data is included.
2. In Streamlit Community Cloud, create an app from the repository's `main` branch.
3. Set **Main file path** to `Main-App/main.py` (the repository root remains the deployment root).
4. Choose Python 3.11 in the app's advanced settings.
5. Add `GROQ_API_KEY` under the app's **Secrets** settings if AI coaching is required.
6. Deploy, test the app, and copy its public URL.
7. Set `STREAMLIT_APP_URL` in `LandingPage/script.js` to that URL and push the landing-page update.

`Main-App/requirements.txt` lists Python packages. Streamlit Community Cloud reads external Debian packages from the repository-root `packages.txt`; this root file includes the native libraries needed by OpenCV. The existing `Main-App/packages.txt` is retained.

### Landing page

Deploy `LandingPage/` as a static site using a host that supports choosing a subdirectory as the publish/root directory. For example, configure the host's publish directory as `LandingPage`. The landing page does not depend on Streamlit and can be hosted separately.

## GitHub workflow

The repository root is `AI-Gym-Trainer`; commit and push changes from there so both application folders stay in the same repository. Before the first commit or any push, inspect `git status`, check ignored secrets, and review staged files. `Main-App/data.db` is ignored and kept local because it contains local application records.

Do not push credentials, `.env` files, virtual environments, caches, or other private local data. If a credential was ever committed or exposed, revoke/rotate it; removing it from a later commit does not invalidate the credential.
