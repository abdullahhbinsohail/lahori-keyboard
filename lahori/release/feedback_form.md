# Feedback form (copy into Google Forms or Microsoft Forms)

Form settings: **do not collect email addresses**, don't require sign-in, and turn off "limit to one response" (it needs sign-in). Put the consent question first and make the rest conditional on "Yes" (use *Go to section based on answer*).

---

**Section 1: Consent** (required)

> This form asks about your experience with Apni Boli. It is optional and anonymous: it does not record your name or email. Please don't paste messages you've sent to anyone; describe the problem instead, or give the single word involved. Answers are used to improve Apni Boli and are summarised on its public GitHub page; individual answers are not published with any identifying details. You can skip any question.

Do you agree to share feedback on these terms?
- Yes, continue → Section 2
- No → end of form ("No problem, thanks for trying the keyboard!")

**Section 2: Your keyboard**

1. Which school are you at? *(short answer, optional)*
2. How long have you used Apni Boli? *(less than a day / a few days / a week or more)*
3. Which languages do you type in? *(tick all: Roman Urdu / English / Punjabi / other)*

**Section 3: Suggestions**

4. How often did suggestions get in your way? *(never / sometimes / often)*
5. Describe one suggestion that annoyed you: what you typed (one word), what the bar showed, and what you wanted. *(paragraph, optional)*
6. Did the keyboard ever push you into a spelling you don't use? Which one? *(paragraph, optional)*
7. Is there a spelling you use that it never suggests? *(short answer, optional)*
8. Would you keep using it? *(yes / maybe / no)* Why? *(optional)*

---

Add each form response that describes a problem to `testing/annoyance_log.csv` as a row with round `release`, participant `F01`, `F02`... (an F code instead of a P code; `report.py` accepts both).
