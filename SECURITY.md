# Security

- Do not commit API keys or secrets to this repository.
- `jobs.db` is a local runtime database and should not be committed (it's listed in `.gitignore`).
- If you accidentally commit secrets, rotate them immediately and remove them from git history using tools like `git filter-repo` or `bfg`.
- To report a security issue, open a private issue or contact the repository owner directly.
