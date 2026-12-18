# Feedback form

Live: https://docs.google.com/forms/d/e/1FAIpQLScpVQxyL2pNPDURlCd1pdyQxj3Oobe0hxgcXCw9LzOpYqLl8Q/viewform

Settings: **Collect email addresses: Do not collect**; **Limit to 1 response: Off** (nobody has to sign in). All questions are multiple choice except the last (optional improvement idea); question 1 is required and "No" ends the form.

**Title:** Apni Boli: quick feedback

**Description:** Takes about a minute. Anonymous: no name or email is collected. Your answers help improve Apni Boli, a Roman Urdu autocorrect keyboard. Please don't paste any of your messages.

| # | Question | Choices |
|---|---|---|
| 1 | Do you agree to share anonymous feedback about Apni Boli? A summary may appear on its public GitHub page. | Yes · No (ends the form) |
| 2 | How long have you been using Apni Boli as your keyboard? | Less than a day · A few days · A week or more |
| 3 | While you were typing, how often did the suggestions above the keys get in your way? | Never · Sometimes · Often |
| 4 | Did Apni Boli ever change words you already spell your own way, like kia, nhi or kr? | No, never · Sometimes · Often |
| 5 | When you made a real typo (like "assignmnet"), did it suggest the right word? | Yes, usually · Sometimes · Rarely |
| 6 | Which languages do you usually mix when you type? (checkboxes) | Roman Urdu · English · Punjabi |
| 7 | Compared to the keyboard you used before, typing with Apni Boli feels… | Easier · About the same · Harder |
| 8 | How easy was it to install Apni Boli and turn it on? | Easy · A bit confusing · Hard |
| 9 | Would you keep using Apni Boli as your main keyboard? | Yes · Maybe · No |
| 10 | How old are you? (optional; broad ranges so nobody can be identified) | Under 16 · 16–18 · 19–22 · 23 or older · Prefer not to say |
| 11 | What's one thing that would make Apni Boli better for you? (optional, short answer) | Free text |

To use the answers: Responses → ⋮ → **Download responses (.csv)** → save as `lahori/feedback/form_responses.csv` → `python lahori/tools/import_feedback.py`.
