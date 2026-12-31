# Contributing

This repo is a free library of small automations people can copy and ship.

If you built a cleaner version of one of these, or a new automation that saved you real time, please share it.

## What to add

One automation per folder. Keep the same shape as the existing ones:

```
automations/06-your-automation-name/
  README.md
  workflow.json          # if n8n fits
  *.py                   # optional Python version
  samples/
```

Folder names use a two-digit number plus a short kebab-case name. The next free number is the next folder. Do not reuse numbers.

## README checklist

- The problem in one sentence
- Who it is for
- A short step list or diagram
- Setup in under 10 minutes
- Credentials as placeholders
- How to test it
- Cost notes
- A few "make it yours" ideas

## Ground rules

- No real secrets, customer names, or private data
- Sample data should be obviously fake (`example.com` is fine)
- Prefer boring, readable flows over clever ones
- If the automation talks to email, default to drafts unless sending is the whole point
- Keep the tone plain and useful

## How to propose a change

1. Fork the repo
2. Add or edit one automation
3. Run `python3 scripts/validate.py` and `python3 -m unittest discover -s tests -v`
4. Open a pull request and say what problem the automation solves

You can also open an issue with a sketch if you want feedback before you build it.

Thanks for sharing the useful version.
