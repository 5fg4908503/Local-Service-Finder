# Local Service Finder MVP (Flask)

A lightweight hyperlocal service directory for places like Kaliganj. Users can search services, view provider profiles, and providers can submit listings.

## Features
- Homepage with search and category filters
- Provider profile page
- Add Service form (submissions are pending approval)
- Admin dashboard to approve/delete providers
- SQLite database with starter seed data

## Quick start
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000`.

### Admin access
Use query parameter key:

`/admin?key=admin123`

Set your own key with env var:

```bash
export ADMIN_KEY='your-secret-key'
```

## Next suggested upgrades
- Auth for users/providers
- Real booking flow
- Paid featured listing
- Review and rating submissions
