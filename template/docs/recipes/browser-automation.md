# Recipe: drive a website when there is no API

Use this only when a system offers no API and no export. It is the most fragile kind of
integration: sites change without warning.

## Before you start

- Look again for an API, an export file, or an email notification you could read instead.
- Read the site's terms of use. If they forbid automation, stop and tell the client.
- **Never get around a CAPTCHA or any "are you a robot" check.** When one appears, the
  automation stops for that item and puts it in a queue for a person.

## Setup

```bash
uv add playwright                      # then write a decision note
uv run playwright install chromium
```

## How it fits the project

A website is an integration like any other: `integrations/<site>.py` with an interface,
a fake, and the real class that uses Playwright.

- **Reading** a page (opening it, finding the form, reading a table) is a read function.
- **Submitting** a form, clicking "send", "pay" or "delete" is an action: an action
  type in `ACTION_TYPES`, executed only by a handler, behind the gate.
- In dry run the gate never calls the handler, so nothing is submitted. A useful
  preview: the read function can report which fields it would fill.

## Rules learned the hard way

1. **Test on local pages, never on a real site.** Save a few representative pages as
   HTML files in `fixtures/pages/` and point Playwright at them (`file://...`). Include
   the awkward ones: a form inside a frame, a popup, a multi-step form, a phone field
   with a mask.
2. **Read back what you typed.** After filling a field, read its value and compare;
   sites reformat phone numbers and drop characters.
3. **Check the result after submitting.** Look for the confirmation message. No
   confirmation means the action failed: raise an error, do not assume success.
4. **Rules first, the model second.** Match fields by their name, label and type with
   plain rules. Call the model only for forms the rules cannot map; that keeps cost low.
5. **One browser, one site at a time, with pauses.** Parallel browsers come later, with
   the client's agreement, and each one uses about 1 GB of memory.
6. **Set a timeout on every step** and take a screenshot into `logs/` when a step fails
   (check first that the page shows no personal data).
7. **Expect breakage.** Write in the handoff runbook: "if the site changed, the run
   fails with <this message>; here is who to call".

## Guardrail tests to add

- the page layout changed (a field is missing) → clean error, nothing submitted;
- a CAPTCHA is present → item goes to the human queue, nothing submitted;
- the same item twice → one submission only.
