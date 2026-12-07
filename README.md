# Firefox AI Window Remote Settings Prompts

This repository stores and manages system prompts and generation configurations for Firefox's AI Window features using Remote Settings.

Data in this repo should be viewed as the main source of truth.

# Repository & File Structure

## Overall

```
ai-window-remote-settings-prompts/
└── prompts/
    ├── <major_version_number>
        ├── <feature_1>/
            ├── <model_1>.md
            ├── <model_1>.json
            ...
        ├── <feature_2>/
            ├── <model_1>.md
            ├── <model_1>.json
            ...
        ...
```

Prompts are organized using the pattern: `prompts/<feature>/<model>.{json,md}`.

Each prompt option consists of two files:
- **`.json` file**: contains `metadata` and generation `parameters`
- **`.md` file**: contains the actual system prompt text in markdown format

### Example: Chat Feature

Folder:
```
prompts/
  chat/
    v1/
      ├── gemini2.5-flash-lite.json
      ├── gemini2.5-flash-lite.md
      ├── gpt-oss-120b.json
      ├── gpt-oss-120b.md
      ├── qwen3-235b-a22b-instruct-2507-maas.json
      ├── qwen3-235b-a22b-instruct-2507-maas.md
    ...
  ...
```

`model_name.json`:
```json
{
  "feature": "chat",
  "version": "1.0",  # <major_version>.<minor_minor>
  "model": "qwen3-235b-a22b-instruct-2507-maas",
  "is_default": true,
  "parameters": {
    "temperature": 1.0
  },
}
```
`model_name.md`:
```
You are a helpful assistant ...
```

# Remote Settings Update Principal

This section lists important rules to follow when updating PROD remote settings to ensure the correctness of the data in the remote.

## Terminology

1. **Major version**: Increment the major version when making significant changes to prompt content or functionality that would break compatibility with the current version or require code changes.
2. **Minor version**: Increment the minor version for minor prompt tuning and parameter updates that don't significantly impact the prompt's purpose or require code changes.

## Rules

1. Remote settings must contain the **LATEST** minor version for **EACH** combination of major version, feature, and model.
2. When incrementing a new major version, **create** a new version directory along with a new record (e.g., v1.x -> v2.0 creates a new directory and record while keeping v1.x). This is necessary to maintain support for previous versions. All breaking features (e.g. the addition of new tools) should get a new major version number.
3. When incrementing a new minor version, **edit** the existing record (e.g., v1.0 -> v1.1 updates the same record).
4. Only keep the latest minor version for each major version to avoid accumulating unnecessary historical data and reducing network transfer overhead.
5. For major version increments, first update remote settings with the new major version, then update the local config's major version reference and fallback prompts in MC to match.
6. For each feature & major version combination, only one model should be set as default (`is_default === true`).

# Prompt Owners

Please refer to the following table for the owners of each prompt and config.

| Feature | Owners |
|---------|-------|
| chat | Tom Zhang, Mohan Zhang |
| conversation-suggestions-assistant-limitations | Molly Shillabeer |
| conversation-suggestions-followup | Molly Shillabeer |
| conversation-suggestions-memories | Molly Shillabeer |
| conversation-suggestions-sidebar-starter | Molly Shillabeer |
| title-generation | Mohan Zhang |
| memories | Chris DiPersio, Chidam Gopal |

# Remote Settings Updates

Updates to remote-settings itself will occur via an hourly cronjob running the code in the [remote-settings-ai-window-prompts-updater](https://github.com/mozilla/remote-settings-ai-window-prompts-updater) repository. 

# Deprecated Features

A feature that no current Firefox reads has a `lifecycle.toml` in its folder
(`prompts/<feature>/` or `prompts_v2/features/<feature>/`). Its records stay in
Remote Settings for older releases, but only keep-alive changes are allowed, and
each one requires a `[[maintenance]]` entry in that file.

To deprecate a feature, copy this template into its folder as `lifecycle.toml`
and fill it in:

```toml
# This feature is deprecated: no current Firefox reads it. Only keep-alive
# changes are allowed, and each one requires a [[maintenance]] entry below.

deprecated_on = YYYY-MM-DD
reason = "Bug NNNNNNN <why this feature is no longer read>"
replaced_by = ""  # successor feature, or "" if removed outright
last_firefox = 0  # last release that reads this feature (0 = never shipped)

# One entry for each change made after deprecation.
```

To make a keep-alive change later, add a `[[maintenance]]` entry at the bottom
of the file in the same PR. E.g:

```toml
[[maintenance]]
date = 2027-03-02
change = "Moved to <new-model>; the old endpoint retires 2027-04-01"
```

`test.py` checks the fields: `deprecated_on` must be a date, `reason` can't be
empty, `replaced_by` can't name the feature itself, and `last_firefox` must be
0 or higher. It also fails any PR that changes a deprecated feature without
adding a new `[[maintenance]]` entry.

# Testing a Branch in Firefox

To try a branch's prompts in a local Firefox without rebuilding it, compile the
branch into Remote Settings records and import them into a throwaway profile:

```sh
python3 tools/build_rs_records.py --ref origin/my-branch
```

See [docs/testing-in-firefox.md](docs/testing-in-firefox.md) for the prefs to
set and the Browser Console import step.

