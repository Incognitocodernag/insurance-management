# Insurance Management

A Django prototype for maintaining policy categories and policies, recording customer applications, tracking their approval status, and handling customer questions. The app is for local demonstration and coursework. It does not process payments, calculate insurance prices, issue policies, or process claims.

## Local setup on Windows

Use Python 3.14 and run these commands in PowerShell from the folder containing `manage.py`:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Generate a local signing key:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Replace the placeholder value for `DJANGO_SECRET_KEY` in `.env` with the generated value. Keep `.env` private; Git ignores it.

Create a clean local database and administrator account, then start the development server:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Open `http://127.0.0.1:8000/`. Use only fabricated data for demonstrations. The app uses SQLite locally and prints contact-form email to the terminal by default. It does not send email unless you explicitly configure a provider.

## Development checks

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

`migrate` creates the database from the committed migrations. Run `makemigrations` only after intentionally changing a model.

## Private data and credentials

- Never commit `.env`, SQLite database files, media uploads, passwords, SMTP credentials, or signing keys.
- Use `git status --short` and inspect the staged file list before each commit or push.
- `media/` is separate from static source files and is excluded from Git.
- The development server is bound to loopback above; do not expose it to the public internet.

## License

See `LICENSE`.
