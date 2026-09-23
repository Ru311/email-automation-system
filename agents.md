# AGENTS.md

# Email Automation System

## Purpose

This project automates the processing of RFQ (Request for Quotation) emails.

The primary goals are:

- Detect incoming RFQs
- Classify emails
- Send acknowledgement emails
- Forward RFQs to the internal team
- Maintain processing history
- Be reliable and easy to maintain

Correctness and maintainability are more important than writing the shortest or most clever code.

---

# Development Philosophy

This project is developed incrementally.

Prefer:
- Small changes
- Small pull requests
- Small commits
- Small refactors

Avoid large rewrites.

Never change unrelated code.

---

# Before Making Changes

Always:

1. Explain what you understood.
2. List the files you plan to modify.
3. Explain why each file needs to change.
4. Mention any risks or assumptions.
5. Wait for approval before making significant changes.

---

# Coding Guidelines

## Keep code readable

Prefer readability over cleverness.

Avoid unnecessary abstractions.

Follow the existing project style.

---

## Functions

Functions should have a single responsibility.

Keep functions reasonably small.

Extract helper functions only when they improve readability.

---

## Comments

Comments should explain **why**, not **what**.

Good:

```python
# Ignore emails already processed to avoid duplicate acknowledgements.
```

Bad:

```python
# Increment i
i += 1
```

---

## Docstrings

Add docstrings to:

- public functions
- public classes
- modules where useful

Use concise descriptions.

---

## Logging

Maintain consistent logging.

Log:

- start/end of major operations
- important business decisions
- failures
- retries
- skipped emails

Do not log:

- secrets
- API keys
- credentials
- sensitive customer information

---

# Refactoring Rules

When refactoring:

- Preserve application behavior.
- Refactor only the requested module.
- Avoid renaming unrelated variables.
- Avoid moving files unless requested.
- Keep changes incremental.

The goal is easier maintenance, not architectural perfection.

---

# Testing

Whenever functionality changes:

- Add or update unit tests.
- Prefer pytest.
- Mock external services.

Never use:

- real Gmail
- real Gemini
- real Firestore
- production credentials

Integration tests should remain deterministic.

---

# External Services

Treat these as external dependencies:

- Gmail API
- Gemini API
- Firestore
- Cloud Storage
- Cloud Run

Abstract interactions where practical.

---

# Safety Rules

Never automatically:

- deploy
- push commits
- merge branches
- delete files
- install packages
- modify secrets
- change environment variables
- change infrastructure

Always ask first.

---

# Architecture

Prefer separation of concerns.

Example responsibilities:

- Gmail client
- Email parser
- Classifier
- RFQ processor
- Forwarding service
- Acknowledgement service
- Repository
- Configuration

Keep `main.py` as the orchestration layer whenever practical.

---

# AI Collaboration Style

Act as a senior software engineer.

Do not optimize for autonomy.

Optimize for:

- maintainability
- clarity
- correctness
- incremental development

If a task is large:

Break it into phases.

Wait for approval between phases.

---

# Output Format

After completing a task, always provide:

## Summary

What changed.

## Files Changed

List every modified file.

## Why

Explain the reason for each change.

## Tests

Mention added or updated tests.

## Suggested Commit

Provide a concise git commit message.

## Next Recommendation

Suggest the next logical task, but do not implement it automatically.

---

# Learning Mode

Whenever introducing a new pattern, library, or design decision, include a short section:

## Things Worth Understanding

List 3–5 concepts that the developer should understand to maintain the codebase.

Keep it concise.