# ICON PUCLIC SCHOOL – School Management System (Starter)

## Included
- Admin email/password login (single admin role)
- Single branch (Branch 1)
- Student registration and student list
- Combined fee payment: School Fee, Bus Fee, Exam Fee, Other Charges, Late Fine
- One combined receipt number per payment; print / Save as PDF
- Local JSON backup and restore
- Google Drive backup upload (requires your Google OAuth Client ID)

## Important setup
This is a deployable first working foundation, not a pre-connected account. You must connect your own Supabase and Google Cloud projects. Never share your service-role key or Google client secret.

### A. Supabase shared database
1. Create a project at https://supabase.com/
2. Open SQL Editor and run `schema.sql`.
3. Go to Authentication > Users and create the one admin email/password.
4. Copy the admin user's UUID.
5. In SQL Editor run:
   `insert into public.admin_profiles(id, full_name) values ('PASTE-UUID-HERE','School Admin');`
6. In Project Settings > API copy Project URL and anon/public key.
7. Open `app.js` and replace `YOUR_SUPABASE_PROJECT_URL` and `YOUR_SUPABASE_ANON_KEY`.

The app is configured for one branch (Branch 1).

### B. Run / publish
- For local testing, serve this folder using VS Code Live Server or `python -m http.server 8000`, then open http://localhost:8000.
- For GitHub Pages, upload `index.html` and `app.js` to the repository root. Keep `schema.sql` and this README for setup reference.
- Use HTTPS for hosted use.

### C. Google Drive backup
1. Open https://console.cloud.google.com/
2. Create/select a Google Cloud project; enable Google Drive API.
3. Configure OAuth consent screen and create an OAuth Client ID of type Web application.
4. Add your exact hosted origin (e.g. `https://YOURNAME.github.io`) to Authorized JavaScript origins.
5. Paste the Client ID into `GOOGLE_CLIENT_ID` in `app.js`.
6. In Backup & Settings choose Connect Google Drive. After permission, the app uploads a dated JSON backup into the connected Drive.
The Google access token is session-only. Google Drive is a backup target, not the live database.

## Current scope / next development
This starter implements the core data flow. Before production use, add student editing/deactivation, class/fee schedules, dues/discounts/advance allocation, payment reversal controls, audit log, automated scheduled backups, and stronger restore validation. Test with sample data before entering real student records.
