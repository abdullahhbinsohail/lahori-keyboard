# Feedback from users

Two ways in. Run `python lahori/tools/import_feedback.py` after adding either; it writes `evidence/feedback.md`.

1. **Feedback form.** Live at https://docs.google.com/forms/d/e/1FAIpQLScpVQxyL2pNPDURlCd1pdyQxj3Oobe0hxgcXCw9LzOpYqLl8Q/viewform . Google Forms → Responses → ⋮ → **Download responses (.csv)** → save here as `form_responses.csv`. The form's first question must be the consent question (it contains the word "agree"); only "Yes" rows count. Don't collect emails in the form settings; if a personal column sneaks in, the script drops it.
2. **Messages sent to you directly** (WhatsApp, Instagram, in person). Ask first: "Can I use your message as anonymous feedback in my project?" Only then add a row to `messages.csv` with a code (M01, M02 …), never a name or number, and `permission` = `yes`.
